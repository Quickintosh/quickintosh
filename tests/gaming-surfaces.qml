pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Window
import Quickshell
import Quickshell.Io
import Quickshell.Services.Notifications
import Quickshell.Wayland
import qs.services
import qs.rosa.overlays as Rosa
import qs.rosa.services as Services
import qs.ui.dock
import qs.ui.topbar.menubar.applemenu
import qs.ui.topbar.menubar.globalmenu
import qs.ui.topbar.statusarea
import qs.ui.topbar.statusarea.controlcenter
import qs.ui.topbar.statusarea.notifcenter
import qs.ui.topbar.statusarea.spotlight
import qs.ui.topbar.statusarea.volume
import qs.ui.widgets
import qs.ui.switcher

ShellRoot {
    id: shell
    // This fixture replaces shell.qml inside the private session bus.
    NotificationServer {
        inlineReplySupported:true
        bodyMarkupSupported:true
        actionsSupported:true
        imageSupported:true
        onNotification: notification => NotifService.receive(notification)
    }
    property bool measuring:false
    property double changedAt:0
    property int choice:0
    property bool changedProtonFlag:false
    property var retainedLibrary:null
    property var retainedOverlay:null
    property var retainedPanel:null
    property string noticeKey:""
    property string axisAction:""
    property int pulseReplies:0
    property int stopReplies:0
    Connections {
        target:Controllers
        function onFeedbackResult(ok,active){
            if(!ok)return
            if(active)shell.pulseReplies++
            else shell.stopReplies++
        }
    }
    property var mailTarget: null
    property int mailOrigin:0
    property bool initialQuiet:false
    function mailFocus(box,index,part) {
        return box.pageIndex===Math.floor(index/box.pageSize) &&
            box.panel.navigator.current?.objectName==="quickgaming-"+part+"-"+(index%box.pageSize)
    }
    function inboxState(){
        if(gaming.overlay?.section!=="inbox")return
        const box=gaming.overlay.subview
        if(!box)return
        return [box.pageIndex,box.pageSize,box.messages.indexOf(mailTarget),box.messages.indexOf(box.expanded),
            box.selection?.action,box.selectedIndex,box.hasSelection,box.panel.navigator.current?.objectName,
            box.viewport?.height,box.viewport?.contentHeight,box.viewport?.contentY,box.unit,NotifService.unreadCount]
    }
    property var focusedButton:null
    property int focusedId:0
    property string screenshot:""
    Connections {
        target: CaptureState
        function onScreenshotSaved(path) {shell.screenshot=path}
        function onError(message) {console.error("Worker capture",message)}
    }
    Connections {
        target:shell.measuring ? gaming.browser : null
        function onGameChanged() {
            const uid=gaming.browser?.game?.uid || ""
            if(!uid.startsWith("manual:"))return
            shell.choice=Number(uid.slice(7))
            shell.changedAt=Date.now()
        }
    }
    Connections {
        target:shell.measuring ? gaming.browser?.Window.window || null : null
        function onFrameSwapped() {
            if(!shell.changedAt)return
            console.log("QI_PRESENT "+shell.changedAt+" "+Date.now()+" "+shell.choice)
            shell.changedAt=0
        }
    }
    property bool ccOpened: false
    property bool showAccessories: false
    property bool launchAttempted: false
    property bool failedAttempted: false
    property double videoObservation:0
    property int sinkChoice:-1
    property bool extraArt:false
    property bool showArt:false
    property bool animateArt:false
    property int padEvents:0
    property int btEvents:0
    property int eventStage:0
    property double eventStart:0
    readonly property var samplePad: ({id:34567,name:"Test Controller",player:1,
        family:"PlayStation",connection:"Bluetooth",battery:82,link:"virtualLink",profile:"",mapped:true})
    property int lastEventAt:0
    LazyLoader {
        id:isle
        active:false
        Rosa.Island {
            onFlashed:kind=>{if(kind==="peri")shell.padEvents++;if(kind==="bt")shell.btEvents++}
        }
    }
    property bool notifCenterOpened: false
    property bool appleMenuOpened: false
    property bool spotlightOpened: false
    property bool power: false
    property bool popover: false
    property bool desktop: false
    property bool showDock: false
    property bool showSearch: false
    property bool showSwitch: false
    property int count: 0
    property var saved: null
    property string selected: ""
    property bool sampleWindow: false
    property bool secondWindow: false
    property bool guideSeen: false
    readonly property bool catalogPhotos: Quickshell.env("QI_SURFACES").includes("samplePhotos")
    readonly property string photos:Quickshell.env("HOME")+"/covers/"
    // Widget scenarios have no game process. The shell integration test uses
    // a mapped Wayland game and exercises the production window binding.
    property bool panelFixture:false
    Binding {target:Controllers;property:"gameWindowReady";when:shell.panelFixture;value:true}
    readonly property bool overlayPreview: Quickshell.env("QI_SURFACES").includes("newOverlay")
    FloatingWindow {
        visible:shell.sampleWindow
        title:"First"
        implicitWidth:300;implicitHeight:180;color:"#254575"
        Image {anchors.fill:parent;visible:shell.overlayPreview;source:!visible ? "":shell.catalogPhotos?shell.photos+"0.webp":Quickshell.shellDir+"/assets/wallpapers/daniel-leone.jpg";fillMode:Image.PreserveAspectCrop}
    }
    FloatingWindow {
        visible:shell.secondWindow
        title:"Second"
        implicitWidth:300;implicitHeight:180;color:"#253055"
        Image {anchors.fill:parent;visible:shell.overlayPreview;source:!visible ? "":shell.catalogPhotos?shell.photos+"5.webp":Quickshell.shellDir+"/assets/wallpapers/jonatan.jpg";fillMode:Image.PreserveAspectCrop}
    }
    Connections {
        target:Controllers
        function onSystemAction(code){if(code===5)shell.guideSeen=true}
    }
    Component.onCompleted: {
        if(Quickshell.env("WLR_BACKENDS")!=="headless" || Quickshell.env("QUICKINTOSH_ISOLATED")!=="1") {
            Quickshell.exit(2)
            return
        }
        SettingsPreferences.accessibility.controllerNavigation=!Quickshell.env("QI_SURFACES").includes("guideIdle")
    }
    IpcHandler {
        target:"rice"
        function gaming(): void { Controllers.openQuickGaming() }
    }
    Gaming {id: gaming; active:true; locked:false}
    property bool inQuickGaming:false
    Binding {target:GameMode;property:"quickGaming";value:gaming.immersive || shell.inQuickGaming}
    property real beforeAudio:-1
    property var retainedCard:null
    property string cardMove:""
    property string lastMusicStep:""
    property string lastClipStep:""
    property string hideTarget:""
    function panelPress(name) {
        const panel=gaming.overlay
        const target=panel?.navigator.targets().find(t=>t.objectName==="quickgaming-"+name)
        if(!target || !panel.navigator.select(target))return false
        Controllers.method="controller"
        panel.navigate(0)
        return true
    }
    ControllerDesktop {shell:shell}
    ControlCenter { id:cc; opened:shell.ccOpened;onClosing:shell.ccOpened=false }
    ControlGallery {}
    NotifCenter { opened:shell.notifCenterOpened;onClosing:shell.notifCenterOpened=false }
    AppleMenuWindow { opened:shell.appleMenuOpened;onCloseRequested:shell.appleMenuOpened=false }
    PowerConfirmWindow { action:shell.power?"logout":"";onCancelled:shell.power=false;onConfirmed:Quickshell.exit(19) }
    StatusSubMenuWindow {
        opened:shell.popover
        xPos:400
        onCloseRequested:shell.popover=false
        contentComponent:Component { VolumePanel {} }
    }
    LazyLoader { active:shell.showDock; Dock {} }
    LazyLoader { id:switcherView;active:shell.showSwitch; WindowSwitcher{} }
    LazyLoader {
        active:shell.showSearch
        SpotlightWindow {
            opened:shell.spotlightOpened
            onOpenRequested:shell.spotlightOpened=true
            onCloseRequested:shell.spotlightOpened=false
        }
    }
    WidgetGallery {}
    PanelWindow {
        id: canvas
        anchors {left:true;right:true;top:true;bottom:true}
        WlrLayershell.layer: WlrLayer.Bottom
        color:"#151828"
        visible:true
        Image {
            anchors.fill:parent
            visible:shell.catalogPhotos && !shell.showArt
            source:visible ? shell.photos+"0.webp":""
            fillMode:Image.PreserveAspectCrop
        }
        Row {
            anchors.centerIn:parent
            spacing:24
            visible:shell.showAccessories
            Column {
                spacing:14
                WidgetView {widgetData:({type:"gamepads",size:"s",theme:"light",material:"solid",id:"preview"})}
                WidgetView {widgetData:({type:"gamepads",size:"s",theme:"dark",id:"preview"})}
            }
            Column {
                spacing:14
                WidgetView {widgetData:({type:"gamepads",size:"m",theme:"dark",id:"preview"})}
                WidgetView {widgetData:({type:"gamepads",size:"m",theme:"light",material:"solid",id:"preview"})}
            }
            WidgetView {widgetData:({type:"gamepads",size:"l",theme:"dark",id:"preview"})}
        }
        Grid {
            visible:shell.showArt
            columns:5
            anchors.centerIn:parent
            rowSpacing:12
            columnSpacing:12
            Repeater {
                model:shell.showArt ? Controllers.layouts.slice(shell.extraArt?16:1,shell.extraArt?undefined:16) : []
                delegate:Rectangle {
                    id: tile
                    required property var modelData
                    width:Math.min(355,(canvas.width-96)/5)
                    height:Math.min(width*.63,(canvas.height-80)/3)
                    radius:18;color:"#242634"
                    PadView {
                        id:drawing
                        width:tile.width-14;height:tile.height-36
                        anchors.horizontalCenter:parent.horizontalCenter;y:6
                        layout:tile.modelData[0]
                        device:({layout:layout,family:tile.modelData[2],
                            touchpads:style==="PlayStation"?1:layout==="steam"?2:0,
                            player:1,axes:[0,1,2,3,4,5],buttons:Array.from({length:["elite","edge"].includes(layout)?21:16},(_,i)=>i)})
                        live:true
                        interactive:false
                    }
                    Text {anchors.bottom:parent.bottom;anchors.bottomMargin:8;anchors.horizontalCenter:parent.horizontalCenter;color:"white";text:I18n.tr(tile.modelData[1])}
                }
            }
        }
        GlobalMenuBar {visible:!shell.showArt && !shell.catalogPhotos;anchors.left:parent.left;anchors.top:parent.top}
        Column {
            id: controls
            visible:!shell.showAccessories && !shell.showArt && !Controllers.quickMenu && !shell.catalogPhotos
            anchors.centerIn:parent
            spacing:20
            Button {id:source; width:250;height:50;text:"Menu"; onClicked:shell.count++}
            TextField {id:entry; width:250;height:54;placeholderText:"Text"}
            Button {width:250;height:50;text:"Panel";onClicked:shell.popover=true}
        }
        ControllerScope {
            id: desktopNavigation
            area:"desktop"
            active:shell.desktop
            priority:5
            scope:controls
            onDismissed:shell.desktop=false
        }
        WidgetContextMenu {id: widgetMenu;onChosen:option=>shell.selected=option}
    }
    function input(code) { Controllers.dispatch(code,Controllers.pad?.player || 1) }
    property var keyFixture:null
    property string keyStep:""
    property string keyStart:""
    function keyClick(key,panel=gaming.overlay) {
        if(!panel?.activeFocus || !panel.enabled || !panel.visible)return false
        // A key can unload its own page. Parent the test event to the
        // private window so the release is still delivered after a tab swap.
        const root=panel.Window.window?.contentItem
        if(!root)return false
        if(!keyFixture || keyFixture.parent!==root)
            keyFixture=Qt.createQmlObject("import QtTest; TestEvent {}",root)
        return keyFixture.keyClick(key,Qt.NoModifier,1)
    }
    function check(name) {
        const current=Controllers.activeScope
        return current?.area===name && current.owner && Controllers.remote==="navigate"
    }
    // Check Qt's actual highlight, delegate and viewport. The page index can
    // remain correct while a ListView reset leaves the first row highlighted.
    function highlightVisible(page, item=page) {
        if(item instanceof ListView) {
            const row=item.currentItem,mark=item.highlightItem
            if(!row?.visible || !mark?.visible || item.currentIndex!==page.index ||
                row.index!==page.index || row.modelData?.id!==page.selected?.id ||
                !(item.height>0) || Math.abs(mark.y-row.y)>1 || Math.abs(mark.height-row.height)>1)return false
            const start=Math.max(item.contentY,row.y)
            const end=Math.min(item.contentY+item.height,row.y+row.height)
            return end-start>=Math.min(item.height,row.height)*.8
        }
        for(const child of item.children || [])if(highlightVisible(page,child))return true
        return false
    }
    function findField(item) {
        if(item.objectName==="launcher-search-field")return item
        for(const child of item.children || []) {
            const match=findField(child)
            if(match)return match
        }
        return null
    }
    function perform(name) {
        if(!Controllers.connected || Controllers.locked || !SettingsPreferences.ready || !I18n.ready) return false
        // Other scenarios start after local profile selection.
        if(gaming.community.signingIn && !Quickshell.env("QI_SURFACES").includes("firstPlayer")){
            if(!gaming.community.person.id)return false
            gaming.community.close()
            return false
        }
        if(name==="guideIdle") return Controllers.pad?.origin==="SDL Virtual" && Controllers.status.guide===true &&
            Controllers.remote==="observe" && !Controllers.page && !Controllers.desktop
        if(name==="guideHold") return Controllers.method==="controller" && !Controllers.desktop &&
            Controllers.remote==="navigate" && !gaming.startingConsole && gaming.session.prepared && !!gaming.browser?.game
        if(!SettingsPreferences.accessibility.controllerNavigation && !name.startsWith("steer") && !Quickshell.env("QI_SURFACES").includes("guideIdle"))
            SettingsPreferences.accessibility.controllerNavigation=true
        if(name==="deskExtra")return !!gaming.windows.find(w=>w.appId==="org.example.OtherGame") &&
            gaming.appId==="org.example.LiveGame" && !gaming.immersive && gaming.running.retained.length===1
        if(name==="deskExtraReady")return gaming.immersive && gaming.running.games.length===2 &&
            gaming.running.foreground?.uid==="manual:0" && gaming.running.others[0]?.item.uid==="manual:1" &&
            !gaming.opening && !Controllers.page && gaming.gameFocused
        if(name==="deskExtraGone")return gaming.running.games.length===1 && gaming.gameFocused &&
            gaming.running.foreground?.uid==="manual:0"
        if(name==="deskGame")return gaming.appId==="org.example.LiveGame" && !gaming.immersive
        if(name==="deskApp"){
            const title={uid:"steam:42",applications:["steam_app_42","steamwebhelper.exe"]}
            const helper=gaming.windowInfo({appId:"steamwebhelper.exe"})
            return gaming.appId==="org.example.Spreadsheet" && !gaming.immersive &&
                gaming.windows.some(h=>h.appId==="org.example.LiveGame") &&
                !gaming.launchMatches(title,helper,0) &&
                !gaming.launchMatches(title,{ids:["steam_app_43"],pid:123},123) &&
                gaming.launchMatches(title,{ids:["steam_app_42"],pid:456},123)
        }
        if(name==="deskLibrary"){
            if(!gaming.immersive && !gaming.attaching && !Controllers.page){Controllers.openQuickGaming();return false}
            return gaming.immersive && !gaming.running.recovering && !gaming.startingConsole &&
                gaming.browser?.sessionVisible && !gaming.browser.busy && gaming.running.games.length===1 &&
                gaming.browser.runningEntry?.uid==="manual:0" && gaming.attachedHandle?.appId==="org.example.LiveGame" &&
                !gaming.starting && !gaming.opening && !gaming.community.current && !!gaming.community.state &&
                !gaming.community.state.games.length && !gaming.community.error
        }
        if(name==="deskWarning"){
            if(!gaming.running.visible){gaming.browser.launch(gaming.browser.games.find(g=>g.uid==="manual:1"),false);return false}
            return gaming.running.page==="warning" && gaming.runningView?.selected?.id==="return" &&
                    gaming.running.foreground?.uid==="manual:0" && !gaming.community.current
        }
        if(name==="deskResume"){
            if(["warning","current"].includes(gaming.running.page)){gaming.runningView.navigate(0);return false}
            return !Controllers.page && gaming.gameFocused && gaming.appId==="org.example.LiveGame" && !gaming.tracking
        }
        if(name==="attachLive" || name==="attachAgain") {
            if(gaming.appId!=="org.example.LiveGame" || gaming.attaching)return false
            if(!gaming.immersive){Controllers.openQuickGaming();return false}
            return !gaming.browser && !gaming.overlay && !gaming.opening && !gaming.entering &&
                   !Controllers.page && gaming.session.prepared && GameMode.quickGaming && !GameMode.manual &&
                   gaming.statusVisible && gaming.gameVisible && gaming.gameHandle===gaming.activeWindow &&
                   Controllers.route==="direct" && Controllers.remote==="direct" && Controllers.gameId==="manual:0" &&
                   Controllers.currentTitle===gaming.entry?.name && !gaming.tracking && !gaming.starting
        }
        if(name==="attachQuiet")return !gaming.statusTitle && !Controllers.page && gaming.immersive &&
             gaming.gameVisible && gaming.activeWindow===gaming.attachedHandle && Controllers.gameId==="manual:0"
        if(name.startsWith("award")){
            const s=gaming.community
            if(!s.state || !s.prepared)return false
            if(name==="awardReady")return s.serviceReady && !s.closing && !!s.person.id && s.state.network==="off" &&
                s.current==="manual:0" && !s.error && !s.commands.length
            if(name==="awardEnable"){
                SettingsPreferences.accessibility.gamingAlerts=true
                return s.current==="manual:0" && !s.updates.length && s.allowBanners && !gaming.statusTitle
            }
            if(name==="awardLive")return s.updates.length===1 && gaming.statusAlert && gaming.statusIcon==="award" &&
                gaming.statusDetail==="Horizonte" && !Controllers.page && gaming.activeWindow===gaming.attachedHandle
            if(name==="awardNoCopy")return s.updates.length===1 && s.updates[0].kind==="achievement" &&
                s.current==="manual:0" && !gaming.statusTitle
            if(name==="awardCopied")return !s.busy && s.updates.length===2 && s.updates[0].kind==="backup" &&
                s.updates[1].kind==="achievement" && !s.current && !gaming.gameVisible && !s.error
        }
        if(name==="liveMotion")return gaming.capture.capturing && !gaming.statusTitle && !Controllers.page
        if(name==="localTime" || name==="localHolding" || name==="localReady"){
            const hub=gaming.socialView,s=gaming.community
            if(!gaming.browser?.game || gaming.browser.busy)return false
            if(!hub){s.open("game",gaming.browser.release);return false}
            if(!s.state || s.error || s.busy || s.pendingDetail || !s.progress.save)return false
            if(name==="localReady")return !s.state.games.length && !s.progress.focus &&
                hub.sheet.rows.map(r=>r.id).join(",")==="sources,back"
            if(!s.progress.focus || s.progress.focus.seconds<1)return false
            if(name==="localTime") {
                shell.choice=s.progress.focus.seconds
                return !!s.state.games.length && !hub.sheet.rows.some(t=>["saves","awards","sources"].includes(t.id))
            }
            return shell.choice===s.progress.focus.seconds
        }
        if(name==="localLeave"){
            const hub=gaming.socialView
            if(hub){hub.navigate(1);return false}
            return !gaming.community.visible && !gaming.browser?.covered
        }
        if(name.startsWith("board")){
            const hub=gaming.socialView,s=gaming.community,b=gaming.browser
            if(name==="boardBack"){
                if(hub){input(1);return false}
                return !s.visible && !b.covered
            }
            if(!hub){
                if(name==="boardHome" && b?.game && !b.busy)input(8)
                return false
            }
            if(!s.state || s.busy || s.pendingDetail || s.error)return false
            const mode=hub.mode,d=hub.directory,page=hub.sheet
            if(name==="boardHome")return mode==="home" && d?.friend?.name==="Lia Martins" && !!d.face &&
                !!s.person.picture && hub.contacts.length===6 && s.state.network==="off" &&
                s.people.every(p=>!p.online && !p.excerpt)
            if(name==="boardFriends"){
                if(mode==="home"){input(page.selected?.id==="friends"?0:12);return false}
                return mode==="friends" && d?.showPreview && d.friend?.name==="Lia Martins"
            }
            if(name==="boardNext"){
                if(page.index===0){input(12);return false}
                return mode==="friends" && d?.friend?.name==="Rafa Lima"
            }
            if(name==="boardSelect"){
                if(mode==="friends"){input(8);return false}
                return mode==="conversations" && d?.friend?.name==="Lia Martins" &&
                    s.preview && d.friend.excerpt==="Me avisa quando terminar a corrida?"
            }
            if(name==="boardPrivate"){
                SettingsPreferences.notifications.previews="never"
                return !s.preview && !hub.previews && s.people.every(p=>!p.excerpt)
            }
            if(name==="boardChat"){
                if(mode==="conversations"){input(0);return false}
                return mode==="chat" && hub.conversation?.messages?.length===3 && !hub.contact.unread
            }
            if(name==="boardContact"){
                if(mode==="chat"){input(3);return false}
                return mode==="friend" && d?.visiting && d.recent[0]?.seconds===8150 && hub.contact?.name==="Lia Martins" && !s.state.conversation
            }
            if(name==="boardOptions"){
                if(mode==="friend"){input(6);return false}
                return mode==="friendOptions" && page.rows.some(r=>r.id==="portrait") && page.rows.some(r=>r.id==="block")
            }
            if(name==="boardTalk"){
                if(mode==="friendOptions"){input(1);return false}
                if(mode==="friend"){input(2);return false}
                return mode==="chat" && hub.conversation?.messages?.length===3 && hub.stack[hub.stack.length-1]?.name==="conversations"
            }
            if(name==="boardReturn"){
                if(mode!=="home"){input(1);return false}
                return s.people.every(p=>!p.excerpt)
            }
            if(name==="boardMe"){
                if(mode==="home"){input(4);return false}
                return mode==="me" && !!d?.mine && s.state.games.length===5
            }
            if(name==="boardRecent"){
                if(!hub.inRecent){input(12);return false}
                return !!d?.target && !!d.game
            }
            if(name==="boardDetails"){
                if(mode==="me"){input(0);return false}
                return mode==="game" && !!s.progress.focus && !s.progress.save?.path
            }
        }
        if(name.startsWith("social")){
            const hub=gaming.socialView,s=gaming.community,lib=gaming.browser
            if(name==="socialBack"){
                if(hub){input(1);return false}
                return !s.visible && !lib.covered
            }
            if(!hub){
                if(name==="socialHome" && lib?.game && !lib.busy)input(8)
                if(name==="socialGame" && lib?.game && !lib.busy)s.open("game",lib.release)
                return false
            }
            if(!s.state || s.busy || s.pendingDetail || s.error)return false
            const mode=hub.mode, page=hub.sheet
            function press(id) {
                const idx=page.rows.findIndex(item=>item.id===id)
                if(idx<0 || page.rows[idx].disabled)return false
                page.index=idx
                input(0)
                return false
            }
            if(name==="socialHome")return mode==="home" && !page.rows.some(row=>row.id==="activity") && s.state.network==="off"
            if(name==="socialBatch"){
                if(lastMusicStep!==name) {
                    lastMusicStep=name
                    for(let i=0;i<21;i++)s.post("notice",{kind:"clip",title:"Test "+i,silent:true})
                }
                return mode==="home" && s.newUpdates===21
            }
            if(name==="socialUpdates"){
                if(mode==="home")return press("updates")
                if(mode!=="updates" || s.newUpdates>=21 || !s.newUpdates || !page.selected?.item)return false
                noticeKey=page.selected.id
                return !page.selected.item.unread && !!s.updates[20].unread
            }
            if(name==="socialIncoming"){
                if(lastMusicStep!==name){lastMusicStep=name;s.post("notice",{kind:"clip",title:"Incoming",silent:true})}
                return mode==="updates" && s.updates.length===22 && page.selected?.id===noticeKey && page.index===1 && highlightVisible(page)
            }
            if(name==="socialEnd"){
                if(page.index<21){input(12);return false}
                return page.index===21 && page.selected?.item?.title==="Test 0" && !page.selected.item.unread && highlightVisible(page)
            }
            if(name==="socialClear"){
                if(mode==="updates")return press("clear")
                return mode==="clear" && hub.clearSnapshot.length===22
            }
            if(name==="socialMore"){
                if(lastMusicStep!==name){lastMusicStep=name;s.post("notice",{kind:"download",title:"After confirmation",silent:true})}
                return mode==="clear" && s.updates.length===23 && hub.clearSnapshot.length===22
            }
            if(name==="socialCleared"){
                if(mode==="clear")return press("clearUpdates")
                return mode==="updates" && s.updates.length===1 && s.updates[0].title==="After confirmation" && !!page.selected && highlightVisible(page)
            }
            if(name==="socialFirstCode"){
                if(hub.entry){hub.entry.field.text="Rio";hub.entry.field.accepted();return false}
                if(mode==="home")return press("me")
                if(mode==="me")return press("profile")
                if(mode==="profile" && !hub.waitingForName)return press("address")
                return mode==="address" && s.person.name==="Rio" && s.person.address.length===76
            }
            if(name==="socialMe"){
                if(mode==="home"){input(4);return false}
                return mode==="me" && hub.directory && !hub.directory.recent.length && !hub.directory.summary.length
            }
            if(name==="socialConversations"){
                if(mode==="home"){input(8);return false}
                return mode==="conversations" && hub.directory?.friend?.name==="Maya" && page.selected?.player.unread===1
            }
            if(name==="socialContacts"){
                if(mode==="conversations"){input(1);return false}
                if(mode==="home")return press("friends")
                return mode==="friends" && hub.contacts.length===1 && hub.sheet.selected?.player?.unread===1
            }
            if(name==="socialPerson"){
                if(mode==="friends"){input(0);return false}
                return mode==="friend" && hub.contact?.name==="Maya"
            }
            if(name==="socialChat"){
                if(mode==="friend")return press("talk")
                return mode==="chat" && hub.conversation?.messages?.length===3 && !hub.contact.unread
            }
            if(name==="socialQuick"){
                if(mode==="chat"){input(2);return false}
                return mode==="quick"
            }
            if(name==="socialEditReply"){
                if(!hub.entry){input(2);return false}
                return mode==="quick" && hub.editing==="reply" && hub.entry.field.text===page.selected?.label
            }
            if(name==="socialSaveReply"){
                if(hub.entry){hub.entry.field.text="Uma última volta?";hub.entry.field.accepted();return false}
                return mode==="quick" && page.selected?.label==="Uma última volta?" && s.state.messages.length===3
            }
            if(name==="socialDraft"){
                if(mode==="quick"){input(0);return false}
                return mode==="chat" && !!hub.entry?.field.text && !!hub.draft
            }
            if(name==="socialQueued"){
                if(hub.entry){hub.entry.field.accepted();return false}
                return hub.conversation?.messages?.length===4 && !!hub.conversation?.messages[3]?.queued &&
                    !hub.draft && hub.disconnected
            }
            if(name==="socialName"){
                if(mode==="home")return press("me")
                if(mode==="me")return press("profile")
                if(mode==="profile" && !hub.entry)return press("name")
                return !!hub.entry && !!Controllers.typing
            }
            if(name==="socialProfile"){
                if(hub.entry){hub.entry.field.text="Rio";hub.entry.field.accepted();return false}
                return mode==="profile" && s.person.name==="Rio"
            }
            if(name==="socialPhotoMenu"){
                if(mode==="profile")return press("avatar")
                return mode==="avatar" && page.selected?.id==="portrait" && !s.person.picture
            }
            if(name==="socialPhotoPicker"){
                if(!hub.importing)return press("portrait")
                const browser=hub.fileBrowser
                if(!browser?.count)return false
                if(browser.split && browser.selectedFile!=="test-photo.jpg"){input(12);return false}
                return hub.importing==="portrait" && (!browser.split || browser.photo)
            }
            if(name==="socialPhoto"){
                if(hub.importing){if(hub.fileBrowser?.split)input(0);else hub.submit("portrait",Quickshell.env("HOME")+"/test-photo.jpg");return false}
                return mode==="avatar" && s.person.picture.startsWith("file:") && page.rows.some(r=>r.id==="removePortrait")
            }
            if(name==="socialPhotoRemove"){
                if(s.person.picture)return press("removePortrait")
                if(mode==="avatar"){input(1);return false}
                return mode==="profile" && !s.person.picture
            }
            if(name==="socialWallpaper"){
                if(mode==="profile")return press("background")
                return mode==="background" && !s.person.background && !!hub.personal?.portraits && page.selected?.id==="customBackground"
            }
            if(name==="socialCustom"){
                if(hub.importing){hub.submit("background",Quickshell.env("HOME")+"/test-photo.jpg");return false}
                if(!s.person.background)return press("customBackground")
                return s.person.background.startsWith("file:") && !s.person.picture && page.rows.some(r=>r.id==="resetBackground")
            }
            if(name==="socialReset"){
                if(s.person.background)return press("resetBackground")
                if(mode==="background"){input(1);return false}
                return mode==="profile" && !s.person.background
            }
            if(name==="socialCancelDelete"){
                if(mode==="profile")return press("removeProfile")
                return mode==="removeProfile" && page.selected?.id==="back" && !!s.person.id && s.person.name==="Rio"
            }
            if(name==="socialAddress"){
                if(mode==="removeProfile"){input(0);return false}
                if(mode==="profile")return press("address")
                return mode==="address" && !!s.person.address && s.person.address.length===76 && s.state.network==="off"
            }
            if(name==="socialPrivacy"){
                if(mode==="address"){input(1);return false}
                if(mode==="profile")return press("privacy")
                return mode==="privacy" && !s.person.show_time && !s.person.show_game && !s.person.show_awards
            }
            if(name==="socialProfiles"){
                if(mode==="privacy"){input(1);return false}
                if(mode==="profile")return press("profiles")
                if(mode!=="profiles" || page.selected?.id!=="create")return false
                input(14);input(13)
                return s.state.profiles.length===1 && page.selected?.id==="create"
            }
            if(name==="socialNew"){
                if(hub.entry){hub.entry.field.text="Theo";hub.entry.field.accepted();return false}
                if(s.state.profiles.length===1)return press("create")
                return s.state.profiles.length===2 && s.person.name==="Theo" && !s.person.address
            }
            if(name==="socialSwitch"){
                if(s.person.name==="Theo")return press("profile:"+s.state.profiles[0].id)
                if(mode==="profiles" || mode==="profile" || mode==="me"){input(1);return false}
                if(mode==="home")return press("friends")
                return mode==="friends" && s.person.name==="Rio" && !!s.person.address && s.state.network==="off"
            }
            if(name==="socialConsent"){
                if(mode==="friends"){input(2);return false}
                return mode==="connect" && page.selected?.id==="back" && s.state.network==="off"
            }
            if(name==="socialGame")return mode==="game" && !!s.progress.save && !s.progress.focus &&
                page.rows.map(t=>t.id).join(",")==="sources,back"
            if(name==="socialSources"){
                if(mode==="game"){input(2);return false}
                return mode==="sources"
            }
            if(name==="socialImport"){
                if(mode==="sources")return press("imports")
                return mode==="imports"
            }
            if(name==="socialAwards"){
                if(mode==="imports"){hub.submit("watch",Quickshell.env("HOME")+"/example-awards.json");return false}
                return mode==="awards" && !!s.progress.watchReadable && s.progress.achievements.length===3 && page.unlocked===1
            }
            if(name==="socialChanged"){
                return mode==="awards" && !!s.progress.watchChanged && page.unlocked===1 && page.rows[0]?.id==="refreshAwards" &&
                    page.selected?.item?.name==="Horizonte" && page.index===1 && highlightVisible(page)
            }
            if(name==="socialRefresh"){
                if(s.progress.watchChanged)return press("refreshAwards")
                return mode==="awards" && page.unlocked===2 && page.selected?.item?.name==="Horizonte" && highlightVisible(page) && !s.updates.some(u=>u.kind==="achievement")
            }
            if(name==="socialPin"){
                if(mode==="awards"){input(0);return false}
                if(mode==="achievement" && !hub.selectedAward?.pinned)return press("pin")
                return mode==="achievement" && !!hub.selectedAward?.pinned
            }
            if(name==="socialUnwatch"){
                if(mode==="achievement"){input(1);return false}
                if(mode==="awards"){
                    if(!page.selected?.item?.pinned || !highlightVisible(page))return false
                    return press("imports")
                }
                if(mode==="imports")return press("unwatch")
                return mode==="removeImport" && page.selected?.id==="back" && !!s.progress.watch && highlightVisible(page)
            }
            if(name==="socialKeep"){
                if(mode==="removeImport"){input(0);return false}
                if(mode==="imports"){input(1);return false}
                return mode==="awards" && !!s.progress.watch && page.unlocked===2
            }
            if(name==="socialRemove"){
                if(mode==="game")return s.progress.watch ? press("awards") :
                    !s.progress.achievements.length && !page.rows.some(r=>r.id==="awards") && page.rows.some(r=>r.id==="saves")
                if(mode==="awards")return press("imports")
                if(mode==="imports")return press("unwatch")
                if(mode==="removeImport" && lastMusicStep!==name){lastMusicStep=name;return press("removeImported")}
                return false
            }
            if(name==="socialFolder"){
                if(mode==="achievement" || mode==="awards"){input(1);return false}
                if(mode==="game")return press("sources")
                if(mode==="sources"){hub.submit("folder",Quickshell.env("HOME")+"/example-data");return false}
                return mode==="saves" && !!s.progress.save?.readable && !s.progress.save?.auto && !s.progress.backups.length
            }
            if(name==="socialBackup"){
                if(!s.progress.backups.length)return press("backup")
                return mode==="saves" && s.progress.backups.length===1 && s.progress.backups[0].count===1
            }
            if(name==="socialRestore"){
                if(mode==="saves")return press("copy:"+s.progress.backups[0].id)
                return mode==="restore" && page.selected?.id==="back"
            }
            if(name==="socialRestored"){
                if(mode==="restore" && lastMusicStep!==name){lastMusicStep=name;return press("restoreNow")}
                return mode==="saves" && s.progress.backups.length===2 && s.progress.backups[0].reason==="restore"
            }
            if(name==="socialData") {
                if(mode==="saves"){input(1);return false}
                return mode==="game" && page.rows.map(t=>t.id).join(",")==="awards,saves,sources,back"
            }
            return false
        }
        if(["tunePlaylist","tuneReorder","tuneMoved","tuneSavedOrder","tuneOrderBack"].includes(name)) {
            const hub=gaming.musicHub
            if(!hub || hub.audio.busy || hub.audio.error || hub.pending)return false
            if(name==="tunePlaylist"){
                if(hub.mode==="home"){input(14);input(0);return false}
                return hub.mode==="playlist" && hub.activeList.title==="Calma" && hub.collection.items.length===6 &&
                    hub.sheet.selected?.item?.title==="One More Time"
            }
            if(name==="tuneReorder"){
                if(!hub.reorder){input(3);return false}
                return hub.mode==="playlist" && hub.sheet.reorderMode
            }
            if(name==="tuneMoved"){
                if(hub.queuedPick<0 && hub.sheet.index===0){input(12);return false}
                return hub.reorder && hub.sheet.index===1 && hub.sheet.selected?.item.title==="One More Time"
            }
            if(name==="tuneSavedOrder"){
                if(hub.reorder){input(0);input(1);return false}
                if(hub.mode==="home"){if(!hub.shelf?.choices.length)return false;input(0);return false}
                return hub.mode==="playlist" && hub.sheet.index===0 && hub.sheet.selected?.item.title==="Space Song"
            }
            if(name==="tuneOrderBack"){
                if(hub.mode!=="home" || hub.onRight){input(1);return false}
                return hub.shelf?.section==="lists"
            }
        }
        if(name==="tuneDiscover"){
            if(!gaming.audio.visible){gaming.audio.open("discover");return false}
            const landing=gaming.musicHub?.discovery
            return !!landing && !gaming.audio.busy && landing.bands.length>=4 && !GameImages.musicScene
        }
        if(name==="tuneSuggest"){
            const landing=gaming.musicHub?.discovery
            if(!landing)return false
            if(!landing.band){input(12);return false}
            return landing.row.key==="suggest" && !!landing.selected?.id
        }
        if(name==="tuneDiscoverBack"){
            if(gaming.audio.visible){input(1);return false}
            return !!gaming.browser?.mediaLanding
        }
        if(name==="tuneCollection" || name==="tuneHistory" || name==="tuneCollectionBack"){
            const hub=gaming.musicHub
            if(name==="tuneCollectionBack"){
                if(hub){input(1);return false}
                return !gaming.audio.busy && !!gaming.browser?.mediaLanding && !gaming.browser.covered
            }
            if(!hub){input(2);return false}
            if(hub.mode!=="home" || hub.audio.busy || !hub.samples.all)return false
            const target=name==="tuneCollection"?"lists":"recent"
            if(hub.shelf.section!==target){input(12);return false}
            return hub.shelf.choices.length===(name==="tuneCollection"?6:7)
        }
        if(["tuneMusic","tunePlaying","tuneBrowse","tuneAlbum","tuneAlbumPlay","tuneBack",
                "tunePlayer","tuneLyrics","tuneSize","tuneSync","tuneMissing","tuneList","tuneQuit"].includes(name)){
            const lib=gaming.browser, hub=gaming.musicHub, audio=gaming.audio
            if(!lib || gaming.startingConsole || audio.busy || audio.error)return false
            const landing=lib.mediaLanding, mode=hub?.mode, now=hub?.now
            if(name==="tuneMusic"){
                if(lib.tab!==3){lib.go(3);return false}
                return landing?.picks.length===8 && !!landing.cover && !audio.running && !audio.player
            }
            if(name==="tunePlaying"){
                if(!hub){
                    audio.open("now")
                    audio.send({op:"play",ids:landing.picks.map(t=>t.id)})
                    return false
                }
                if(!audio.own || !MprisState.isPlaying || !now?.upcoming)return false
                if(MprisState.position<76){now.seek(78);return false}
                return now.title==="Midnight City" && now.upcoming.title==="The Less I Know The Better"
            }
            if(name==="tuneBrowse"){
                if(hub){input(1);return false}
                return landing?.picks.length===7 && landing.hasPlayer && landing.selected.album==="Currents"
            }
            if(name==="tuneAlbum"){
                if(!hub){input(0);return false}
                return mode==="album" && hub.collection.items.length===1 && hub.request.label==="Currents"
            }
            if(name==="tuneAlbumPlay"){
                if(mode==="album"){input(0);return false}
                return mode==="now" && MprisState.isPlaying && now?.title==="The Less I Know The Better"
            }
            if(name==="tuneBack"){
                if(hub){input(1);return false}
                return landing && !lib.covered && landing.picks.length===7
            }
            if(name==="tunePlayer") {
                if(!hub){
                    const items=audio.library.picks
                    const index=items.findIndex(t=>t.title==="Faróis")
                    if(index<0)return false
                    audio.open("now");audio.send({op:"play",ids:[items[index].id,items[0].id]})
                    return false
                }
                if(!MprisState.isPlaying || now?.title!=="Faróis")return false
                if(MprisState.position<93){now.seek(94);return false}
                return true
            }
            if(name==="tuneLyrics"){
                if(mode==="now"){input(10);return false}
                return now?.lyrics && now.timed && now.currentLine>=3 && now.lines.length===8 && !now.watchLyrics
            }
            if(name==="tuneSize"){
                if(now.magnification===0){input(7);input(12);return false}
                return now.browsing && now.magnification===1
            }
            if(name==="tuneSync"){
                if(now.browsing){input(4);return false}
                return now.timed && now.currentLine>=3
            }
            if(name==="tuneMissing") {
                if(now.title==="Faróis"){now.command(3);return false}
                return now.emptyLyrics && !now.waiting && !now.watchLyrics && !now.attempted
            }
            if(name==="tuneList"){
                if(mode==="lyrics"){input(10);return false}
                return mode==="queue" && hub.queue.items?.length===2
            }
            if(name==="tuneQuit"){
                if(mode==="queue"){input(6);return false}
                if(mode==="queueEdit"){hub.open("effects");return false}
                if(mode==="effects"){hub.press("stop");return false}
                if(hub || lib.tab!==0){input(1);return false}
                return !MprisState.hasPlayer && !audio.player
            }
        }
        if(name.startsWith("album")) {
            const library=gaming.browser, hub=gaming.musicHub, audio=gaming.audio
            if(name==="albumLanding" || name==="albumHearing" || name==="albumRecent"){
                if(!library || gaming.startingConsole)return false
                if(library.tab!==3){library.go(3);return false}
                if(hub){input(1);return false}
                const home=library.mediaLanding
                if(!home || audio.busy || !audio.library.picks || library.covered)return false
                if(name==="albumLanding")return !audio.running && !audio.player && !home.picks.length
                if(!home.picks.length || !home.first.heard)return false
                if(name==="albumHearing")return audio.own && home.title==="Distant Lights" && !MprisState.isPlaying
                return !audio.player && !home.hasPlayer && !!home.cover
            }
            if(name==="albumRecentOpen") {
                if(!hub){input(0);return false}
                return !audio.busy && !audio.error && (hub.mode==="album" && hub.collection.items.length===4 ||
                    hub.mode==="now" && audio.own && MprisState.isPlaying)
            }
            if(name==="albumReturn") {
                if(!hub){input(2);return false}
                if(audio.busy || !audio.state)return false
                if(hub.mode==="home"){input(0);return false}
                return hub.mode==="now" && audio.own && !MprisState.isPlaying
            }
            if(name==="albumBack"){
                if(hub){input(1);return false}
                if(library.tab!==0){input(1);return false}
                return !audio.visible && !library.covered
            }
            if(!hub) {
                if(name==="albumOpen" && library && !gaming.startingConsole){
                    if(library.tab!==3)library.go(3)
                    input(2)
                }
                return false
            }
            if(audio.busy || audio.error || (!audio.state && name!=="albumStop"))return false
            const mode=hub.mode
            if(name==="albumOpen")return mode==="home" && !audio.player
            if(name==="albumImport"){
                if(mode==="home"){hub.press("importMusic");return false}
                return mode==="importMusic"
            }
            if(name==="albumTracks") {
                if(mode==="importMusic"){hub.submit("folder",Quickshell.env("HOME")+"/Music");return false}
                return mode==="all" && hub.collection.items.length===4 && hub.sheet.selected?.item.title==="Blue Valley"
            }
            if(name==="albumSong"){if(mode==="all"){input(2);return false};return mode==="song"}
            if(name==="albumLike") {
                if(mode==="song" && !hub.song.liked){hub.press("like");return false}
                if(mode==="song"){input(1);return false}
                return mode==="all" && !!hub.collection.items[0].liked
            }
            if(name==="albumNow"){
                if(mode==="all"){input(0);return false}
                return mode==="now" && audio.own && MprisState.trackTitle==="Blue Valley" && MprisState.isPlaying && !!hub.now?.art
            }
            if(name==="albumLyrics"){
                if(mode==="now"){input(2);return false}
                return mode==="lyrics" && hub.now?.timed && hub.now?.lines.length===6 && !hub.now.watchLyrics
            }
            if(name==="albumQueue"){
                if(mode==="lyrics"){input(1);return false}
                if(mode==="now"){input(3);return false}
                return mode==="queue" && hub.queue.items?.length===4 && hub.queue.reorderable && hub.queue.provider==="quickgaming"
            }
            if(name==="albumJump") {
                if(mode==="queue" && MprisState.trackTitle==="Blue Valley" && !shell.choice){shell.choice=1;input(12);input(0);return false}
                return mode==="queue" && MprisState.trackTitle==="Distant Lights" && MprisState.isPlaying
            }
            if(name==="albumEffects") {
                if(mode==="queue"){input(1);return false}
                if(mode==="now"){input(6);return false}
                return mode==="effects"
            }
            if(name==="albumEQ") {
                if(mode==="effects"){input(12);input(0);return false}
                if(mode==="tone" && !audio.prefs.gains.some(v=>v!==0)){hub.press("tone:acoustic");return false}
                return mode==="tone" && audio.prefs.gains[2]===3
            }
            if(name==="albumGain") {
                if(mode!=="tone" || !hub.equalizer)return false
                if(!hub.equalizer.adjusting){input(14);input(14);input(11);input(11);return false}
                return hub.equalizer.band===1 && audio.prefs.gains[1]===3 && audio.prefs.gains[2]===3
            }
            if(name==="albumGainReset"){
                if(hub.equalizer?.adjusting){input(2);return false}
                return mode==="tone" && !audio.prefs.gains.some(v=>v!==0)
            }
            if(name==="albumPreset"){
                if(!hub.entry && mode==="tone"){input(4);return false}
                return !!hub.entry && hub.editing==="preset"
            }
            if(name==="albumPresetSaved"){
                if(hub.entry){hub.entry.field.text="Controle";hub.entry.field.accepted();return false}
                return mode==="tone" && audio.prefs.custom.Controle?.length===10
            }
            if(name==="albumPaused") {
                if(mode==="tone" || mode==="effects"){input(1);return false}
                if(mode==="now" && MprisState.isPlaying && shell.choice===1){shell.choice=2;input(0);return false}
                return mode==="now" && !MprisState.isPlaying && audio.state.status==="Paused"
            }
            if(name==="albumStop") {
                if(mode==="now"){input(6);return false}
                if(mode==="effects"){hub.press("stop");return false}
                return mode==="home" && !audio.player && !MprisState.hasPlayer
            }
            return false
        }
        if(name.startsWith("stream")) {
            const cloud=gaming.browser?.cloud
            if(name==="streamPick") {
                if(!cloud?.picking)return false
                if(cloud.selected?.label!=="Xbox Cloud Gaming"){input(12);return false}
                return cloud.index===2 && cloud.selected.id.startsWith("via:")
            }
            const handle=gaming.windows.find(w=>w.appId==="org.example.TestStream")
            if(name==="streamQueue" && cloud?.picking){input(0);return false}
            if(name==="streamDone") {
                if(gaming.overlay && !gaming.gameVisible)gaming.leaveGame("library")
                return !handle && !Controllers.protectedGame && !Controllers.streamMenu &&
                    !!gaming.browser?.game && !gaming.entry && !gaming.browser.busy
            }
            if(!handle || !gaming.entry?.streamKey || !gaming.entry.inputChannel)return false
            // Sway lacks the production plugin's PID/address association.
            // Supply the known disposable toplevel only in the fixture.
            if(!gaming.attachedHandle && gaming.session.isolatedTest)gaming.attachedHandle=handle
            if(!gaming.gameVisible || gaming.starting || gaming.openingVisible || Controllers.busy)return false
            if(name==="streamQueue")return !gaming.streamReady && gaming.awaitingWindow===gaming.entry.uid &&
                !gaming.community.games.length && !gaming.community.current && Controllers.status.guide===true
            if(name==="streamPlay" || name==="streamResume")
                return gaming.streamReady && !gaming.awaitingWindow && gaming.community.games[0]?.streaming===true &&
                    !Controllers.page && gaming.entry.streamProvider==="xbox" && !Controllers.streamMenu &&
                    Controllers.remote==="direct" && Controllers.guideShortcut && Controllers.status.guide===true
            if(name==="streamShelf")return !!gaming.browser?.game && gaming.browser.sessionVisible &&
                gaming.browser.isRunning(gaming.browser.game) && Controllers.streamingNavigation && Controllers.remote==="navigate"
            if(Controllers.page!=="overlay" || !gaming.overlay)return false
            if(["streamBlocked","streamReopen","streamDrop"].includes(name))
                return Controllers.remote==="direct" && Controllers.overlayBlocked && !Controllers.streamMenu &&
                    (name!=="streamDrop" || (!gaming.streamReady && !gaming.community.current && !Object.keys(gaming.streamMeasurements).length))
            if(!Controllers.streamingNavigation || Controllers.overlayBlocked || Controllers.remote!=="navigate")return false
            const view=gaming.overlay
            if(name==="streamTools"){
                if(!view.section){
                    const chosen=view.actions[view.selected].key
                    input(chosen==="tools"?0:14)
                    return false
                }
                return view.section==="tools" && view.subview?.selected?.id==="connection"
            }
            if(name==="streamStale")
                return view.section==="connection" && view.subview?.rows.length===1 && !view.subview.videoFormat &&
                    view.subview.selected?.id==="closeMetrics" && !Object.keys(gaming.streamMeasurements).length &&
                    gaming.streamReady && Controllers.streamingNavigation
            if(name==="streamQuality" || name==="streamFresh"){
                if(view.section==="tools"){input(0);return false}
                const values=gaming.streamMeasurements
                return view.section==="connection" && view.subview?.rows.length===5 && view.subview.videoFormat.includes("1920 × 1080") &&
                    view.subview.selected?.id==="closeMetrics" && values.fps===60 && values.loss===0 &&
                    values.ping===34 && values.junk===undefined && Controllers.streamingNavigation
            }
            if(name==="streamToolsBack"){
                if(view.section==="connection"){input(0);return false}
                return view.section==="tools" && view.subview?.selected?.id==="connection"
            }
            if(name==="streamRail") {
                if(view.section){input(1);return false}
                if(view.actions[view.selected].key!=="game"){input(13);return false}
                return true
            }
            if(name==="streamLeft")return gaming.overlay.actions[gaming.overlay.selected]?.key==="library"
            return gaming.overlay.actions[gaming.overlay.selected]?.key==="game"
        }
        if(name.startsWith("cloud")) {
            const browser=gaming.browser,cloud=browser?.cloud
            if(!cloud || browser.busy || gaming.starting || gaming.openingVisible)return false
            const id=cloud.selected?.id
            function selectChoice(key) {
                const i=cloud.rows.findIndex(row=>row.id===key)
                if(i<0 || cloud.rows[i].disabled)return false
                for(let k=0;k<cloud.rows.length && cloud.index!==i;k++)input(12)
                if(cloud.selected?.id===key)input(0)
                return false
            }
            if(name==="cloudStore"){
                if(!gaming.shop){input(10);return false}
                if(gaming.shop.busy)return false
                if(!gaming.shop.readyEntry?.streams?.length){input(14);return false}
                return gaming.shop.readyEntry.streams.length===2 && gaming.shop.mode==="store"
            }
            if(name==="cloudStoreChoice"){
                if(gaming.shop){input(0);return false}
                return cloud.picking && cloud.fromStore && cloud.activeFocus && cloud.rows.length===3 && id==="local"
            }
            if(name==="cloudStoreReturn"){
                if(cloud.picking){input(1);return false}
                if(!gaming.shop)return false
                if(!gaming.shop.readyEntry?.streams?.length || gaming.shop.busy)return false
                input(1)
                return !gaming.commerce.visible && browser.release?.streams?.length===2
            }
            if(name==="cloudVersions") {
                if(!cloud.visible && browser.release?.streams?.length===2){input(0);return false}
                return cloud.picking && id==="local" && cloud.rows.length===3
            }
            if(name==="cloudRemote") {
                if(id==="local"){input(12);return false}
                return cloud.picking && cloud.selected?.label==="GeForce NOW"
            }
            if(name==="cloudDenied") {
                if(cloud.picking){input(0);return false}
                return browser.launchError?.cloudError==="subscription" && !!browser.failureView && !gaming.entry && !Controllers.gameId
            }
            if(name==="cloudDevice") {
                if(cloud.authorizing)return cloud.device.code==="TEST ONLY" && cloud.rows.length===1
                if(!cloud.busy && id==="login")input(0)
                return false
            }
            if(name==="cloudCancel") {
                if(cloud.authorizing){input(1);return false}
                return cloud.page==="account" && !cloud.busy && !cloud.device && !cloud.account.linked
            }
            if(cloud.busy || cloud.changing || cloud.error)return false
            if(name==="cloudSettings") {
                if(browser.launchError){input(0);return false}
                return cloud.page==="settings" && cloud.accounts.length===2 && id==="account:gfn"
            }
            if(name==="cloudVideo")return cloud.page==="quality"?id==="set:bitrate":selectChoice("quality")
            if(name==="cloudRate") {
                if(cloud.options.bitrate===0){input(14);return false}
                return cloud.options.bitrate===5 && id==="set:bitrate"
            }
            if(name==="cloudStats")return cloud.page==="statistics"?id==="set:stats":selectChoice("statistics")
            if(name==="cloudScale") {
                if(cloud.options.statsScale===100)return selectChoice("set:statsScale")
                return id==="set:statsScale" && cloud.options.statsScale===110
            }
            if(name==="cloudOptions") {
                if(cloud.page==="statistics"){input(1);return false}
                return cloud.page==="videoOptions"?id==="set:decoder":selectChoice("videoOptions")
            }
            if(name==="cloudFsr") {
                if(!cloud.options.fsr)return selectChoice("set:fsr")
                return id==="set:fsr" && cloud.options.sharpness===10
            }
            if(name==="cloudVideoBack"){
                if(cloud.page==="videoOptions"){input(1);return false}
                return cloud.page==="quality" && id==="videoOptions"
            }
            if(name==="cloudInput") {
                if(cloud.page==="quality"){input(1);return false}
                return cloud.page==="interaction"?cloud.options.microphone===false:selectChoice("interaction")
            }
            if(name==="cloudNetwork"){
                if(cloud.page==="interaction"){input(1);return false}
                return cloud.page==="connection"?id==="set:saveBandwidth":selectChoice("connection")
            }
            if(name==="cloudServers" || name==="cloudRestoreZone"){
                if(cloud.page==="connection")return selectChoice("regions")
                if(cloud.page!=="regions" || cloud.regions.length!==2 || cloud.measured)return false
                return id==="region:"+(name==="cloudServers"?"auto":cloud.regions[0].key)
            }
            if(name==="cloudResult"){
                if(!cloud.measured){input(2);return false}
                return cloud.rows[1].value==="16 ms" && cloud.rows[2].value==="—"
            }
            if(name==="cloudChoose"){
                if(cloud.page==="regions")return selectChoice("region:"+cloud.regions[0].key)
                return cloud.page==="connection" && id==="regions"
            }
            if(name==="cloudXbox"){
                if(["interaction","regions","connection"].includes(cloud.page)){input(1);return false}
                return cloud.page==="account"?cloud.provider==="xbox" && cloud.account.linked:selectChoice("account:xbox")
            }
            if(name==="cloudDisconnect")return cloud.page==="logout"?id==="back":selectChoice("logout")
            if(name==="cloudRemoved") {
                if(cloud.page==="logout")return selectChoice("confirmLogout")
                return cloud.page==="account" && !cloud.account.linked && browser.release?.streams?.length===1
            }
            if(name==="cloudReturn") {
                if(cloud.visible){input(1);return false}
                return !browser.launchError && browser.activeFocus && !!browser.release?.localAvailable
            }
            return false
        }
        if(name.startsWith("shopTransfer") && name!=="shopTransfer"){
            const shop=gaming.shop,market=gaming.commerce,mode=shop?.mode,page=shop?.sheet,panel=shop?.transfers
            if(name==="shopTransferClose"){
                if(shop){shop.navigate(1);return false}
                return !!gaming.overlay && !!gaming.gameVisible
            }
            if(name==="shopTransferStill")return !Controllers.page && gaming.gameVisible &&
                market.jobs.some(row=>row.done>0 && ["complete","active"].includes(row.stage))
            if(!shop){
                if(name==="shopTransferOverlay")gaming.overlay?.choose("downloads")
                return false
            }
            if(shop.busy || market.error)return false
            if(name==="shopTransferList" || name==="shopTransferOverlay"){
                if(mode==="store"){input(4);return false}
                return mode==="downloads" && !!panel && !!panel.overlay===(name==="shopTransferOverlay") &&
                    market.jobs.length===4 && market.jobs[0].stage==="active" && market.jobs[0].done>0 &&
                    market.speeds.length>=2 && !!market.estimate(market.jobs[0]) && page.selected?.job?.id===market.jobs[0].id
            }
            if(name==="shopTransferToggle"){
                // The protected game keeps its controller. Exercise the overlay's
                // focused keyboard action without granting fake exclusivity.
                if(panel?.job?.stage==="active"){shop.navigate(2);return false}
                return panel?.job?.stage==="paused"
            }
            if(name==="shopTransferOn"){
                if(panel?.job?.stage==="paused"){shop.navigate(2);return false}
                return panel?.job?.stage==="active"
            }
            if(name==="shopTransferDetail"){
                if(mode==="downloads"){input(0);return false}
                return mode==="job" && page.selected?.id==="pause" && shop.job.total>0 &&
                    shop.job.done>0 && shop.job.speed>0 && page.visualGame?.name===shop.job.name
            }
            if(name==="shopTransferPause"){
                if(mode==="job" && shop.job.stage==="active"){input(0);return false}
                return mode==="job" && shop.job.stage==="paused" && page.selected?.id==="resume"
            }
            if(name==="shopTransferAsk"){
                if(mode==="job"){input(page.selected?.id==="cancelJob"?0:14);return false}
                return mode==="cancelJob" && page.selected?.id==="back" && shop.job.stage==="paused"
            }
            if(name==="shopTransferInfo"){
                if(mode==="cancelJob"){input(0);return false}
                if(mode==="job"){input(page.selected?.id==="jobInfo"?0:12);return false}
                return mode==="jobInfo" && page.selected?.id==="back" && page.jobProtocol==="HTTP" && !shop.job.checksum &&
                    page.rows.some(r=>r.id==="name" && r.value==="Aurora.zip")
            }
            if(name==="shopTransferResume"){
                if(mode==="jobInfo"){input(0);return false}
                if(mode==="job"){
                    if(shop.job.stage==="paused"){input(page.selected?.id==="resume"?0:11);return false}
                    if(shop.job.stage==="active")input(1)
                    return false
                }
                return mode==="downloads" && page.selected?.job?.stage==="active"
            }
            if(name==="shopTransferMoving"){
                if(page.index===0){input(12);return false}
                if(!panel?.moving){input(3);return false}
                return page.index===1 && panel.movingId===market.jobs[1].id
            }
            if(name==="shopTransferPriority"){
                if(market.jobs[1].id===panel.movingId && !shell.choice){shell.choice=1;input(12);return false}
                return page.index===2 && panel.movingId===market.jobs[2].id && page.selected.job.stage==="paused"
            }
            if(name==="shopTransferFront"){
                if(page.index!==0){input(2);return false}
                if(panel?.moving){input(0);return false}
                return page.selected?.job?.stage==="paused" && market.jobs[0].stage==="paused"
            }
            if(name==="shopTransferOptions"){
                if(mode==="downloads"){input(6);return false}
                return mode==="queueOptions" && page.selected?.id==="newDownload"
            }
            if(name==="shopTransferAdd"){
                if(mode==="queueOptions"){input(0);return false}
                return mode==="newDownload" && page.selected?.id==="link"
            }
            if(name==="shopTransferSources"){
                if(mode==="newDownload" || mode==="queueOptions"){input(1);return false}
                if(mode==="downloads"){input(10);return false}
                return mode==="sources" && panel?.sample?.length===3 && !!panel.source.enabled
            }
            if(name==="shopTransferManage"){
                if(mode==="sources"){input(0);return false}
                return mode==="manage" && shop.source?.count===4 && page.selected.id==="toggle"
            }
            if(name==="shopTransferAccounts"){
                if(mode==="manage"){input(1);return false}
                if(mode==="sources"){input(10);return false}
                return mode==="accounts" && market.accounts.Steam===4 && panel?.sample?.length===3
            }
            if(name==="shopTransferSpace"){
                if(mode==="accounts"){input(10);return false}
                return mode==="disk" && market.prefs.capacity>=market.prefs.free && market.prefs.free>0
            }
            if(name==="shopTransferNetwork"){
                if(mode==="disk"){input(10);return false}
                return mode==="preferences" && market.prefs.parallel===1
            }
            if(name==="shopTransferSchedule"){
                if(mode==="preferences"){input(2);return false}
                return mode==="schedule" && page.selected.id==="scheduled" && !market.prefs.scheduled
            }
            if(name==="shopTransferStart"){
                if(page.index===0){input(12);return false}
                if(market.prefs.start===0){input(14);return false}
                return market.prefs.start===15 && page.selected.id==="start"
            }
            if(name==="shopTransferEnable" || name==="shopTransferDisable"){
                if(page.index===1){input(11);return false}
                if(market.prefs.scheduled!==(name==="shopTransferEnable")){input(0);return false}
                return page.selected.id==="scheduled"
            }
            if(name==="shopTransferReturn"){
                if(mode==="schedule"){input(1);return false}
                if(mode==="preferences"){input(10);return false}
                return mode==="downloads" && market.finished.length===1 && market.pending.length===3
            }
            if(name==="shopTransferHistory"){
                if(mode==="downloads"){input(4);return false}
                return mode==="history" && panel?.job?.stage==="complete" && page.rows.length===1
            }
            if(name==="shopTransferAccountsPage"){
                if(mode==="downloads" || mode==="sources"){input(10);return false}
                return mode==="accounts" && page.selected?.label==="Steam"
            }
            if(name==="shopTransferRanks"){
                if(mode==="accounts"){input(12);input(12);input(0);return false}
                return mode==="priority" && page.selected?.id==="preferLibrary" && page.selected.toggle &&
                    page.rows[page.rows.length-1].disabled && page.rows[page.rows.length-1].id==="rank:sources"
            }
            if(name==="shopTransferOff"){
                if(shop.preferLibrary){input(0);return false}
                return mode==="priority" && !page.rows[page.rows.length-1].disabled
            }
            if(name==="shopTransferReorder"){
                input(11);input(0);input(11)
                return shop.movingOrigin==="sources" && shop.order[3]==="sources" && page.index===4
            }
            if(name==="shopTransferDiscard"){
                input(1)
                return mode==="priority" && !shop.movingOrigin && shop.order[4]==="sources" && page.index===5
            }
            if(name==="shopTransferSave"){
                if(shop.order[0]!=="sources" && !market.pendingOrder){
                    input(0);input(11);input(11);input(11);input(11);input(0);return false
                }
                return page.index===1 && market.prefs.originOrder[0]==="sources" && !shop.movingOrigin &&
                    market.products.filter(p=>p.origins[0]?.kind==="https").length===4
            }
            if(name==="shopTransferSourceFirst"){
                if(mode!=="store"){input(1);return false}
                return shop.product?.origins[0]?.kind==="https" && shop.product?.origins[1]?.kind==="store"
            }
            if(name==="shopTransferFilters"){
                if(mode==="store"){input(6);return false}
                if(mode==="options"){input(12);input(0);return false}
                return mode==="filters" && page.selected?.id==="availability" && page.rows.length===5
            }
            if(name==="shopTransferPurchase"){
                input(14);input(12);input(14);input(12);input(12);input(13)
                return shop.availability==="owned" && shop.channel==="Steam" && shop.sorting==="reverse"
            }
            if(name==="shopTransferMatch"){
                if(mode==="filters"){input(3);return false}
                const names=market.products.map(p=>p.name)
                return mode==="store" && market.channel==="Steam" && market.count===4 && market.availability==="owned" &&
                    names.join("/")===names.slice().sort().reverse().join("/")
            }
            if(name==="shopTransferWish"){
                if(market.products.filter(p=>p.favorite).length<4){
                    input(shop.product?.favorite?14:2);return false
                }
                return mode==="store" && !market.filtered && shop.product.favorite
            }
            if(name==="shopTransferWishes"){
                if(mode==="store" && !market.favorites){input(6);return false}
                if(mode==="options"){
                    for(let i=0;i<page.rows.length && page.selected.id!=="wishlist";i++)input(12)
                    input(0);return false
                }
                if(market.favorites && shop.index>0){input(13);return false}
                return mode==="store" && market.favorites && market.count===4 && shop.product.favorite && shop.hero.posters
            }
            if(name==="shopTransferEdition"){
                if(mode==="store"){input(0);return false}
                return mode==="origins" && shop.product.installed && page.rows[1].id==="origin:0"
            }
            if(name==="shopTransferRemoveWish"){
                if(mode==="origins"){input(1);return false}
                if(market.count===4){input(2);return false}
                return market.favorites && market.count===3 && shop.product?.favorite
            }
            if(name==="shopTransferFiltered"){
                if(mode==="downloads" || mode==="sources"){input(10);return false}
                if(mode==="accounts"){input(0);return false}
                return mode==="store" && market.channel==="Steam" && market.count===4 &&
                    market.products.every(p=>p.origins[0]?.label==="Steam" && p.origins[1]?.kind==="https")
            }
            if(name==="shopTransferAll"){
                if(market.channel){input(1);return false}
                return mode==="store" && !market.channel && !market.channelLabel && market.count>=4
            }
            if(name==="shopTransferBack"){
                if(mode==="history"){input(1);return false}
                return mode==="downloads" && page.selected.job.stage==="paused"
            }
            return false
        }
        if(name.startsWith("shop")) {
            const shop=gaming.shop, market=gaming.commerce
            if(name==="shopLeave") {
                if(shop){input(1);return false}
                if(gaming.browser?.tab!==0){input(1);return false}
                return !market.visible && !!gaming.browser && !gaming.browser.covered
            }
            if(!shop) {
                if(name==="shopOpen" && gaming.browser && !gaming.startingConsole)input(10)
                return false
            }
            if(shop.busy || market.error)return false
            const mode=shop.mode
            if(name==="shopOpen")return mode==="store" && !!shop.product && !!market.prefs.folder
            if(name==="shopKeys"){if(mode==="store" && !shop.entry){input(3);return false};return !!shop.entry}
            if(name==="shopSearch") {
                if(shop.entry){shop.entry.field.text=market.products[0].name;shop.entry.field.accepted();return false}
                return market.products.length===1 && !!market.term && !!shop.searchPage?.visible && !shop.hero.visible
            }
            if(name==="shopOptions"){if(mode==="store"){input(6);return false};return mode==="options"}
            if(name==="shopAccounts"){if(mode==="options"){shop.choose("accounts",0);return false};return mode==="accounts"}
            if(name==="shopOwned") {
                if(!market.accounts.Steam){shop.input("steam",Quickshell.env("HOME")+"/steam-test.json");return false}
                if(mode==="accounts"){input(1);return false}
                return mode==="options" && market.accounts.Steam===1
            }
            if(name==="shopSources"){if(mode==="options"){shop.choose("sources",0);return false};return mode==="sources"}
            if(name==="shopSourceKeys"){
                if(!shop.entry){shop.choose("sourceUrl",0);return false}
                const kb=shop.entry.board
                if(!shop.entry.lowercase || !kb.lower || !shop.entry.field.activeFocus)return false
                input(3)
                if(kb.lower)return false
                kb.reset()
                input(0)
                return shop.entry.field.text==="a" && kb.lower && Controllers.typing
            }
            if(name==="shopSourceCancel"){
                if(shop.entry){input(1);return false}
                return mode==="sources" && !shop.editing && !Controllers.typing && !market.sources.length
            }
            if(name==="shopPreview") {
                if(mode==="sources"){shop.input("source",Quickshell.env("HOME")+"/quick-test.json");return false}
                return mode==="preview" && !market.sources.length && shop.preview?.count===1
            }
            if(name==="shopConfirm") {
                if(mode==="preview"){input(0);return false}
                return mode==="store" && market.sources.length===1 && shop.product?.origins.length>=2
            }
            if(name==="shopOrigin") {
                if(mode==="store"){input(shop.searching?8:12);return false}
                return mode==="origins" && shop.product.origins[0].kind==="store" && shop.product.origins[1].kind==="https"
            }
            if(name==="shopReview") {
                if(mode==="origins"){shop.choose("origin:1",0);return false}
                return mode==="review" && shop.review.domain==="downloads.example.invalid" && !market.jobs.length
            }
            if(name==="shopDL") {
                if(mode==="review" || mode==="origins"){input(1);return false}
                if(mode==="store"){input(4);return false}
                return mode==="downloads" && !market.jobs.length
            }
            if(name==="shopPrefs") {
                if(mode==="downloads"){input(2);return false}
                return mode==="preferences" && market.prefs.gameRate===10
            }
            if(name==="shopTransfer") {
                if(mode==="preferences"){input(1);return false}
                if(!market.jobs.length) {
                    if(mode==="downloads"){shop.input("link",Quickshell.env("QI_QUEUE_LINK"));return false}
                    if(mode==="review"){input(0);return false}
                }
                return mode==="downloads" && market.jobs[0]?.stage==="active" && market.jobs[0].done>0
            }
            if(name==="shopPause") {
                if(mode==="downloads"){input(0);return false}
                if(mode==="job" && shop.job?.stage==="active"){input(0);return false}
                return mode==="job" && shop.job?.stage==="paused"
            }
            if(name==="shopResume") {
                if(mode==="job" && shop.job?.stage==="paused"){input(0);return false}
                if(mode==="job"){input(1);return false}
                return mode==="downloads" && ["active","complete"].includes(market.jobs[0]?.stage)
            }
            if(name==="shopComplete")return mode==="downloads" && market.jobs[0]?.stage==="complete"
            if(name==="shopReady"){
                if(mode==="downloads"){input(0);return false}
                return mode==="job" && shop.job?.stage==="complete" && shop.sheet.selected?.id==="files"
            }
            if(name==="shopExtract") {
                if(mode==="downloads" || mode==="job"){input(0);return false}
                if(mode==="files" && shop.files[0].kind==="archive"){input(0);return false}
                if(mode==="add"){input(12);input(0);return false}
                return mode==="files" && shop.files[0]?.kind==="wine"
            }
            if(name==="shopLinked") {
                if(mode==="files"){input(0);return false}
                if(mode==="add"){input(12);input(0);return false}
                return mode==="linked" && gaming.browser.games.some(g=>g.name==="Aurora.zip")
            }
            if(name==="shopRate") {
                if(mode!=="preferences")return false
                if(market.prefs.gameRate===10 && !shell.choice){shell.choice=1;input(12);input(12);input(14);return false}
                return market.prefs.gameRate===15 && shop.sheet.selected?.id==="gameRate"
            }
            return false
        }
        if(name.startsWith("guard")) {
            // This process emulates the verified messages from the guard.
            // The D-Bus contract and exclusivity are tested in gaming-plumber.
            const source={id:700001,origin:"InputPlumber",name:"Composite",mapped:true,player:1,composite:true,
                family:"Xbox",layout:"xbox",conflict:true,buttons:[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14],
                bindings:{0:{tap:115},1:{tap:115},2:{tap:115},3:{tap:115,hold:119},4:{tap:117},
                    5:{tap:114},6:{tap:111},7:{with:4,chord:119},11:{tap:115}}}
            const use=pads=>{Controllers.testRegistry={pads:pads,accessories:pads}}
            const event=(button,down=true)=>gaming.onMessage({button:button,down:down})
            const page=gaming.overlay
            if(name==="guardDirect"){
                if(!page || !page.blocked)return false
                use([source])
                Controllers.managed=true
                event(2)
                event(5)
                return Controllers.page==="overlay" && !Controllers.exclusive && !page.section && !gaming.capture.enabled
            }
            if(name==="guardIdentity"){
                if(!Controllers.exclusive)gaming.onMessage({overlay:true})
                if(!page || page.blocked || Controllers.remote!=="direct")return false
                return Controllers.managedPad?.id===source.id && Controllers.managedAction(2)===115 &&
                    Controllers.promptButton(source,115)===2 && [0,1,3,4,5,6,11].every(b=>Controllers.managedAction(b)===b)
            }
            if(name==="guardShared"){
                use([source,Object.assign({},source,{id:700002,player:2})])
                if(Controllers.managedPad || Controllers.managedAction(2)!==2)return false
                use([Object.assign({},source,{origin:"HHD"})])
                return !Controllers.managedPad && Controllers.managedAction(2)===2
            }
            if(name==="guardActive"){
                use([source])
                return page && !!gaming.capture.canRecord && !gaming.capture.enabled && !page.section
            }
            if(name==="guardRelease"){
                event(2,false)
                event(115)
                return !page.section && !gaming.capture.enabled && !gaming.capture.live
            }
            if(name==="guardConsent"){
                if(!page.section){event(2);return false}
                return page.section==="capture" && page.subview?.mode==="enable" &&
                    !gaming.capture.enabled && !gaming.capture.live
            }
            if(name==="guardDismiss"){
                if(page.subview?.mode==="enable"){event(1);return false}
                return page.section==="capture" && !page.subview?.mode && !gaming.capture.live
            }
            if(name==="guardClosed"){
                if(Controllers.page)event(5)
                return !Controllers.page && !gaming.capture.live && !gaming.capture.enabled
            }
            if(name==="guardRestore"){
                if(Controllers.managed){
                    gaming.onMessage({released:true})
                    use([])
                    Controllers.testRegistry=null
                }
                return !Controllers.exclusive && Controllers.overlayBlocked && !Controllers.managed && !Controllers.page &&
                    gaming.gameFocused && Controllers.remote==="direct"
            }
        }
        if(name==="playCenter") {
            if(!gaming.immersive)return false
            if(!Controllers.page){Controllers.openQuickGaming();return false}
            return !!gaming.overlay && gaming.overlay.immersive && !!gaming.overlay.playing && gaming.overlay.blocked &&
                gaming.overlay.actions[gaming.overlay.selected].key==="game" && !gaming.capture.live && !gaming.capture.enabled
        }
        if(name.startsWith("center") && name.length>6) {
            const view=gaming.overlay
            if(!view)return false
            if(name==="centerBack") {if(view.section)view.back();return !view.section}
            const next=name.slice(6).toLowerCase()
            if(view.section!==next){if(view.section)view.back();else view.openSection(next);return false}
            return !!view.subview && view.section===next && (!!view.subview.rows.length ||
                (next==="sound" && !view.outputs.length && view.subview.description===I18n.tr("No audio outputs available")))
        }
        if(name.startsWith("clips")){
            const lib=gaming.browser
            const menu=gaming.clipsView, cap=gaming.capture
            const shelf=menu?.shelf, home=lib?.mediaLanding
            if(!lib || lib.busy || cap.indexing || cap.galleryError)return false
            function once(...buttons) {
                if(lastClipStep!==name) {
                    lastClipStep=name
                    for(const b of buttons)input(b)
                }
            }
            if(name==="clipsMedia"){
                if(lib.tab!==3){lib.go(3);return false}
                if(!home)return false
                if(home.region===2){input(11);return false}
                if(home.region===0){input(14);return false}
                if(home.focused?.key!=="clips"){input(12);return false}
                return !cap.browsing && !cap.live && !!home.active
            }
            if(name==="clipsLeave"){
                if(menu){input(1);return false}
                return !cap.browsing && home?.active && !lib.covered && home.focused?.key==="clips"
            }
            if(name==="clipsBrowse" && !menu){once(0);return false}
            if(!shelf || !lib.covered || !cap.browsing || cap.live || !shelf.clip)return false
            const current=shelf.clip
            if(name==="clipsBrowse")return shelf.rows.length===4 && current.title==="Salto no deserto" && current.seconds===42
            if(name==="clipsSwitch"){once(14);return current.seconds===24}
            if(name==="clipsReturn"){once(13);return current.seconds===42}
            if(name==="clipsOptions" || name==="clipsAgain"){once(6);return shelf.options?.selected?.id==="rename"}
            if(name==="clipsName"){once(0);return shelf.editing?.field.text==="Salto no deserto"}
            if(name==="clipsRename"){
                if(shelf.editing){shelf.editing.field.text="Volta perfeita";shelf.editing.field.accepted();return false}
                return !shelf.section && current.title==="Volta perfeita" && current.seconds===42
            }
            if(name==="clipsTrash"){once(11,0);return shelf.section==="trash" && shelf.options?.selected?.id==="back"}
            if(name==="clipsCancel"){once(0);return shelf.section==="options" && cap.clips.length===4}
            if(name==="clipsClose"){once(1);return !shelf.section && current.title==="Volta perfeita"}
            if(name==="clipsFilter"){once(4);return menu.galleryFilter===1 && shelf.rows.length===1 && current.favorite}
            if(name==="clipsAll"){once(4);return !menu.galleryFilter && shelf.rows.length===4 && current.favorite}
            if(name==="clipsCut"){
                if(!shelf.trimming){
                    if(current.seconds!==42){input(13);return false}
                    once(2)
                    return false
                }
                return !!cap.timeline && shelf.trimming.length===42000
            }
            if(name==="clipsMove"){once(9,14,14,10,13);return shelf.trimming?.begin===2000 && shelf.trimming.finish===41000}
            if(name==="clipsReview" || name==="clipsSave"){once(0);return shelf.section==="review" && shelf.options?.selected?.id==="saveCut"}
            if(name==="clipsEdit"){once(1);return shelf.section==="trim" && shelf.trimming?.begin===2000 && shelf.trimming.finish===41000}
            if(name==="clipsDone"){
                once(0)
                return cap.clips.length===5 && !shelf.section && Math.abs(current.seconds-39)<.11 &&
                    cap.clips.some(c=>c.title==="Volta perfeita" && c.seconds===42)
            }
            if(name==="clipsExport"){once(3);return shelf.section==="export" && shelf.options?.selected?.id==="directory"}
            if(name==="clipsDirectory"){once(0);return shelf.section==="copy"}
            if(name==="clipsExported"){once(3);return !shelf.section && cap.copiedPath.endsWith(current.key)}
            if(name==="clipsPlay"){once(0);return menu.viewerItem?.playing && menu.viewerItem.player.duration>38000}
            if(name==="clipsPaused"){once(0);return !!menu.viewerItem && !menu.viewerItem.playing}
            if(name==="clipsBack"){once(1);return !menu.uri && current.seconds===39 && !shelf.section}
        }
        if(name.startsWith("draft")){
            const cap=gaming.capture,panel=gaming.overlay
            if(!panel || cap.busy || cap.indexing || cap.galleryError || cap.live)return false
            if(panel.section!=="capture"){panel.openSection("capture");return false}
            const menu=panel.subview
            if(!menu?.sheet)return false
            if(name==="draftGallery"){
                if(!menu.mode){menu.open("gallery");return false}
                return menu.mode==="gallery" && cap.drafts.length===2 && !cap.clips.length
            }
            if(name==="draftPrompt"){
                if(menu.mode==="gallery"){input(0);return false}
                return menu.mode==="draft" && menu.sheet.selected.id==="recover"
            }
            if(name==="draftSaved"){
                if(menu.mode==="draft"){input(0);return false}
                return menu.mode==="gallery" && cap.drafts.length===1 && cap.clips.length===1
            }
            if(name==="draftDiscard"){
                if(menu.mode==="gallery"){input(0);return false}
                if(menu.mode==="draft"){input(12);input(12);input(0);return false}
                return menu.mode==="dropDraft" && menu.sheet.selected?.id==="cancel" && cap.drafts.length===1
            }
            if(name==="draftDone"){
                if(menu.mode==="dropDraft"){input(12);input(0);return false}
                return menu.mode==="gallery" && !cap.drafts.length && cap.clips.length===1
            }
            if(name==="draftBack"){
                if(menu.mode){input(1);return false}
                return true
            }
        }
        if(name.startsWith("video") && !["videoFrame","videoOff"].includes(name)) {
            const capture=gaming.capture
            const panel=gaming.overlay
            const menu=panel?.subview
            const sheet=menu?.sheet
            if(capture.error || capture.busy)return false
            if(!panel) {
                if(name==="videoEnabled")return capture.enabled && capture.live && !!gaming.gameVisible && capture.seconds===5 &&
                    gaming.statusTitle===I18n.tr("Replay enabled")
                if(name==="videoSaved")return capture.clips.length===1 && gaming.statusTitle===I18n.tr("Clip saved")
                if(name==="videoStarted" && capture.manual)return gaming.statusVisible && gaming.statusIcon==="record" &&
                    (capture.timerEnabled===capture.timerVisible || capture.confirmed)
                if(name==="videoPaused" && capture.record==="paused")return capture.recorded>0 && capture.enabled &&
                    capture.timerVisible && gaming.statusVisible && gaming.statusIcon==="paused"
                if(name==="videoRecording" && capture.manual)return capture.record==="active" && capture.capturing && capture.confirmed && !gaming.statusTitle && capture.hideBanners && capture.timerVisible===capture.timerEnabled
                if(name==="videoResumed" && capture.record==="active")return capture.capturing && !gaming.statusVisible
                if(name==="videoDoneAudio")return !capture.manual && capture.clips.length===1 && capture.sound &&
                    gaming.statusTitle===I18n.tr("Recording saved")
                if(name==="videoDone")return !capture.manual && capture.clips.length===2 && gaming.statusTitle===I18n.tr("Recording saved")
                if(name==="videoQuit")return !capture.live && !capture.enabled && !capture.recorded
                if(["videoBuffered","videoStop","videoPaused"].includes(name) && (!capture.capturing || !!gaming.statusTitle))return false
                Controllers.openQuickGaming()
                return false
            }
            if(!panel.section) {
                if(!panel.actions.some(item=>item.key==="capture"))return false
                panel.navigate(panel.actions[panel.selected]?.key==="capture"?0:14)
                return false
            }
            if(!sheet || capture.capturing || capture.scheduled)return false
            function press(key) {
                const index=sheet.rows.findIndex(r=>r.id===key && !r.disabled)
                if(index<0)return false
                sheet.index=index
                menu.navigate(0)
                return true
            }
            if(name==="videoMenu")return panel.section==="capture" && sheet.selected?.id==="enable"
            if(name==="videoOptions"){if(!menu.mode)press("settings");return menu.mode==="settings" && !capture.sound}
            if(name==="videoCounter"){
                if(!capture.timerEnabled && menu.mode==="settings")press("counter")
                return capture.timerEnabled && capture.prefs.gamingCaptureQuiet && sheet.selected?.id==="counter"
            }
            if(name==="videoQuiet" || name==="videoQuietOn"){
                if(capture.prefs.gamingCaptureQuiet!==(name==="videoQuietOn"))press("quiet")
                return sheet.selected?.id==="quiet" && capture.prefs.gamingCaptureQuiet===(name==="videoQuietOn")
            }
            if(name==="videoDestination"){
                if(capture.indexing)return false
                if(menu.mode==="settings")press("destination")
                return menu.mode==="destination" && !!capture.location && capture.availableBytes>0 &&
                    sheet.selected?.id==="folder" && capture.canChangeFolder && !capture.directory
            }
            if(name==="videoPicker") {
                if(menu.mode==="destination")press("folder")
                return menu.directoryPicker?.kind==="folder" && menu.directoryPicker.consoleMode
            }
            if(name==="videoFolder"){
                if(capture.indexing)return false
                const path=Quickshell.env("HOME")+"/Vídeos de teste"
                if(menu.directoryPicker){
                    if(menu.directoryPicker.path!==path)menu.directoryPicker.showDirectory(path)
                    menu.navigate(3);return false
                }
                return menu.mode==="destination" && !!capture.folderId && capture.directory===path &&
                    capture.location===path && capture.folderLabel==="Vídeos de teste"
            }
            if(name==="videoDefault"){
                if(capture.indexing)return false
                if(capture.directory){press("standard");return false}
                return !capture.folderId && capture.location.endsWith("/Videos/QuickGaming")
            }
            if(name==="videoSoundOn"){
                if(!capture.sound)press("sound")
                return menu.mode==="audio" && capture.sound && !capture.timerEnabled
            }
            if(name==="videoRecordReady"){
                if(menu.mode){menu.navigate(1);return false}
                return capture.sound && !capture.enabled && !capture.manual
            }
            if(name==="videoAudio"){
                if(menu.mode==="destination"){menu.navigate(1);return false}
                if(menu.mode==="settings")press("audio")
                return menu.mode==="audio" && !capture.sound && sheet.selected?.id==="sound"
            }
            if(name==="videoQuality"){
                if(menu.mode==="audio"){menu.navigate(1);return false}
                if(menu.mode==="settings")press("video")
                return menu.mode==="video" && capture.resolution===1080 && capture.fps===30
            }
            if(name==="videoReady"){
                if(menu.mode==="video"){menu.navigate(1);return false}
                if(menu.mode==="settings")press("duration")
                return menu.mode==="duration" && menu.draft===30
            }
            if(name==="videoDuration"){
                if(menu.draft===30){
                    // Two minutes plus a fifteen-second adjustment.
                    menu.navigate(9);menu.navigate(3);menu.navigate(14);menu.navigate(14);menu.navigate(2)
                    return false
                }
                return menu.mode==="duration" && menu.draft===135 && capture.duration===30 && !capture.enabled
            }
            if(name==="videoCanceled"){
                if(menu.mode==="duration")menu.navigate(1)
                return menu.mode==="settings" && sheet.selected?.id==="duration" && capture.duration===30
            }
            if(name==="videoEnable"){
                if(menu.mode==="settings"){menu.navigate(1);return false}
                if(!menu.mode)menu.navigate(2)
                return menu.mode==="enable" && menu.draft===30 && !capture.enabled
            }
            if(name==="videoPrompt"){
                if(menu.mode==="settings")menu.back()
                if(!menu.mode)press("enable")
                if(menu.mode!=="enable")return false
                if(menu.draft!==5){menu.navigate(9);return false}
                return !capture.enabled && !capture.live && menu.draft===5
            }
            if(name==="videoGallery") {
                if(!menu.mode)press("gallery")
                return menu.mode==="gallery" && capture.clips.length===2 && !capture.indexing
            }
            if(name==="videoPlay") {
                if(!menu.uri)menu.navigate(0)
                return !!menu.uri && menu.uri.startsWith("file:///")
            }
            if(name==="videoQuit") {
                if(menu.uri || menu.mode==="gallery"){menu.back();return false}
                if(!menu.mode)press("settings")
                if(menu.mode==="settings")press("disable")
                if(menu.mode==="disable")press("apply")
                return false
            }
            if(name==="videoBuffered")return capture.buffered>0 && sheet.selected?.id==="clip"
            if(name==="videoStop"){if(!menu.mode)press("stop");return menu.mode==="stop"}
            press(({videoEnabled:"apply",videoSaved:"clip",videoStarted:"start",videoRecording:"start",videoPaused:"pause",videoResumed:"resume",videoDone:"save",videoDoneAudio:"save"})[name])
            return false
        }
        if(name==="attachLibrary") {
            if(!Controllers.page){gaming.leaveGame("library");return false}
            const view=gaming.browser
            return !!view?.game && !view.busy && view.sessionVisible && view.runningEntry?.uid==="manual:0" &&
                view.runningTitle===Controllers.currentTitle && view.isRunning(view.game) && gaming.gameVisible
        }
        if(name==="attachResume") {
            if(gaming.browser){gaming.browser.resume();return false}
            return !Controllers.page && gaming.gameVisible && gaming.activeWindow===gaming.attachedHandle
        }
        if(name==="attachLeave") {
            if(gaming.immersive){gaming.leaveGame("");return false}
            return !Controllers.page && !GameMode.quickGaming && gaming.gameVisible && Controllers.gameId==="manual:0"
        }
        if(name==="gameSession"){
            if(!gaming.running.visible){gaming.browser.manageGames();return false}
            const menu=gaming.runningView
            if(!menu || !menu.current || menu.busy)return false
            if(!menu.region)menu.navigate(12)
            for(let i=0;i<menu.shortcuts.length && menu.selected?.id!=="inbox";i++)menu.navigate(14)
            return menu.region===2 && menu.selected?.id==="inbox"
        }
        if(name==="gameInbox"){
            if(gaming.runningView){gaming.runningView.navigate(0);return false}
            return !gaming.running.visible && gaming.overlay?.section==="inbox" && !!gaming.overlay.subview &&
                gaming.gameVisible && !gaming.starting && gaming.running.games.length===1
        }
        if(name==="gameInboxBack"){
            if(gaming.overlay?.section==="inbox"){gaming.overlay.back();return false}
            return !!gaming.overlay && !gaming.overlay.section
        }
        if(name==="gamePanelResume"){
            if(gaming.overlay){gaming.overlay.back();return false}
            return !Controllers.page && gaming.gameFocused && !gaming.starting
        }
        if(name==="libraryAgain"){
            if(!Controllers.page){gaming.leaveGame("library");return false}
            return !!gaming.browser?.game && !gaming.browser.busy && gaming.browser.sessionVisible && gaming.gameVisible
        }
        if(name==="anotherGame") {
            if(!gaming.browser?.game || gaming.browser.busy)return false
            if(!gaming.running.visible){gaming.browser.launch(gaming.browser.games.find(g=>g.uid==="manual:1"),false);return false}
            return gaming.running.page==="warning" && gaming.runningView?.selected?.id==="return" &&
                   !gaming.starting && gaming.running.games.length===1
        }
        // These games own their native input. Verify direct routing remains
        // protected and drive the same view functions as the keyboard.
        if(name.startsWith("two") && gaming.running.visible && !Controllers.exclusive &&
                Controllers.route!=="direct")return false
        if(name==="twoView") {
            if(gaming.running.page==="warning"){gaming.runningView.navigate(0);return false}
            return gaming.running.page==="current" && gaming.runningView?.selected?.id==="return" && !gaming.starting
        }
        if(name==="twoCancel") {
            if(gaming.running.page==="current"){gaming.runningView.navigate(1);return false}
            return gaming.running.page==="warning" && gaming.runningView?.selected?.id==="return" && !gaming.starting
        }
        if(name==="twoAllow") {
            if(gaming.runningView?.selected?.id==="return"){gaming.runningView.navigate(14);return false}
            return gaming.running.page==="warning" && gaming.runningView?.selected?.id==="launch" && !gaming.starting
        }
        if(name==="twoGames") {
            if(gaming.running.page==="warning" && !gaming.running.busy) {
                const sheet=gaming.runningView
                if(sheet.index===0)sheet.navigate(12)
                sheet.navigate(0)
                return false
            }
            return !gaming.starting && !gaming.opening && !gaming.browser && !Controllers.page &&
                gaming.gameVisible && gaming.running.games.length===2 && Controllers.gameId==="manual:1" &&
                gaming.gameHandle?.appId==="org.example.OtherGame"
        }
        if(name==="twoLeave") {
            if(gaming.immersive){gaming.leaveGame("");return false}
            return !Controllers.page && !GameMode.quickGaming && gaming.gameVisible &&
                gaming.running.retained.length===2 && !gaming.running.others.length && Controllers.gameId==="manual:1"
        }
        if(name==="twoRefocus") {
            if(gaming.appId!=="org.example.LiveGame"){
                if(!gaming.immersive && Quickshell.env("QUICKINTOSH_ISOLATED")==="1" && Quickshell.env("WLR_BACKENDS")==="headless")
                    gaming.windows.find(item=>item.appId==="org.example.LiveGame")?.activate()
                return false
            }
            return !gaming.immersive && Controllers.gameId==="manual:1"
        }
        if(name==="twoRecovered")return gaming.immersive && gaming.running.games.length===2 &&
            gaming.running.others[0]?.item?.uid==="manual:1" && gaming.gameFocused && !gaming.starting &&
            !gaming.opening && !Controllers.page && !gaming.attaching && !gaming.detaching &&
            gaming.running.foreground?.uid==="manual:0"
        if(name==="twoHeader") {
            if(!Controllers.page){gaming.leaveGame("library");return false}
            return gaming.browser?.runningGames.length===2 && !!gaming.browser?.sessionVisible && !gaming.browser.busy
        }
        if(name.startsWith("card") && ["cardHome","cardAsk","cardBrowse","cardOther","cardBack","cardAgain","cardDismiss","cardReturn"].includes(name)){
            const view=gaming.browser, menu=gaming.runningView
            if(!view || view.busy || gaming.running.games.length!==2)return false
            if(name==="cardHome"){
                if(view.game?.uid!=="manual:2"){
                    if(!view.home)return false
                    view.navigate(14)
                    return false
                }
                return !menu && view.sessionVisible
            }
            if(name==="cardReturn")return !menu && !gaming.running.visible && !gaming.running.pendingLaunch &&
                !gaming.starting && gaming.running.foreground?.uid==="manual:1"
            if(name==="cardAsk" && !menu){view.navigate(0);return false}
            if(!menu)return false
            const same=menu.children.find(c=>c.objectName==="runningCard0")
            if(name==="cardAsk"){
                if(!menu.warning || !menu.group || !same || menu.target?.uid!=="manual:2" || menu.clockMs<590)return false
                retainedCard=same
                return true
            }
            if(name==="cardDismiss"){
                if(menu.list){menu.navigate(1);return false}
                if(!menu.warning || menu.clockMs<590 || menu.cardPhase!==0)return false
                menu.navigate(1)
                return true
            }
            if(name==="cardOther"){
                if(menu.index!==1){menu.navigate(14);return false}
                return menu.game?.uid==="manual:0" && same===retainedCard
            }
            const back=name==="cardBack"
            if(cardMove!==name && (back?menu.list:menu.warning)){
                cardMove=name
                menu.navigate(back?1:0)
                return false
            }
            return cardMove===name && !gaming.starting && same===retainedCard && (back?menu.warning:menu.list) &&
                menu.cardPhase===(back?0:1) && menu.clockMs===590
        }
        if(name==="twoList") {
            if(!gaming.running.visible){gaming.browser.manageGames();return false}
            return gaming.running.page==="list" && gaming.runningView?.rows.length===2
        }
        if(name==="twoNext"){
            const menu=gaming.runningView
            if(menu?.mode==="list" && menu.index===0){gaming.runningView.navigate(14);return false}
            return menu?.mode==="list" && menu.index===1 && menu.game?.uid==="manual:0"
        }
        if(name==="twoConfirm"){
            if(gaming.running.page==="list"){gaming.runningView.navigate(2);return false}
            return gaming.running.page==="close" && gaming.runningView?.selected?.id==="cancel" &&
                gaming.running.marked?.item?.uid==="manual:0"
        }
        if(name==="twoCancelClose"){
            if(gaming.running.page==="close"){gaming.runningView.navigate(1);return false}
            return gaming.running.page==="list" && gaming.runningView?.game?.uid==="manual:0" && !gaming.running.marked
        }
        if(name==="twoBackgroundClosed"){
            const menu=gaming.runningView
            if(menu?.mode==="close" && !gaming.running.busy){
                if(menu.index===0)gaming.runningView.navigate(14)
                if(menu.selected?.id==="confirm")gaming.runningView.navigate(0)
                return false
            }
            return !gaming.running.busy && !gaming.running.visible && gaming.running.games.length===1 &&
                Controllers.gameId==="manual:1" && gaming.gameVisible && !!gaming.browser?.game && !gaming.browser.busy &&
                !gaming.windows.some(w=>w.appId==="org.example.LiveGame") && gaming.gameHandle?.appId==="org.example.OtherGame"
        }
        if(name==="twoSwitch") {
            const menu=gaming.runningView
            if(menu && !gaming.running.busy) {
                if(menu.mode==="list") {menu.index=1;menu.navigate(0)}
                else if(menu.mode==="current")menu.navigate(0)
                return false
            }
            return !Controllers.page && gaming.running.games.length===2 && Controllers.gameId==="manual:0" &&
                gaming.activeWindow===gaming.gameHandle && gaming.gameHandle?.appId==="org.example.LiveGame"
        }
        if(name==="twoOther") {
            if(gaming.running.busy)return false
            if(!Controllers.page && Controllers.gameId==="manual:0"){gaming.leaveGame("library");return false}
            if(gaming.browser?.game && !gaming.browser.busy) {
                gaming.browser.launch(gaming.browser.games.find(g=>g.uid==="manual:1"),false)
                return false
            }
            return Controllers.gameId==="manual:1" && gaming.activeWindow===gaming.gameHandle && gaming.gameHandle?.appId==="org.example.OtherGame" &&
                !Controllers.page && gaming.gameVisible && !gaming.tracking
        }
        if(name==="twoClose") {
            if(!Controllers.page){gaming.leaveGame("library");return false}
            if(!gaming.browser?.game)return false
            if(!gaming.running.visible){gaming.running.manage("manual:1");return false}
            const menu=gaming.runningView
            if(menu?.mode==="current"){menu.index=1;menu.navigate(0);return false}
            return menu?.mode==="close" && menu.index===0
        }
        if(name==="twoAfterClose") {
            const menu=gaming.runningView
            if(menu?.mode==="close" && !gaming.running.busy){menu.index=1;menu.navigate(0);return false}
            return !gaming.running.busy && !gaming.running.visible && gaming.running.games.length===1 &&
                   Controllers.gameId==="manual:0" && gaming.gameVisible && !!gaming.browser?.game && !gaming.browser.busy
        }
        if(name==="twoFinal" && gaming.running.page==="close" && !gaming.running.busy){
            if(gaming.runningView.index===0)gaming.runningView.navigate(14)
            gaming.runningView.navigate(0)
            return false
        }
        if(name==="attachEnded" || name==="twoFinal")return !!gaming.browser?.game && !gaming.browser.playing &&
            !gaming.statusTitle && !gaming.gameVisible && !Controllers.gameId && !!gaming.immersive
        if(name==="quickSearch" || name==="quickSearchAlias") {
            if(!showSearch){showSearch=true;return false}
            if(!spotlightOpened){Controllers.destination("launchpad");return false}
            if(!check("spotlight"))return false
            const scope=Controllers.activeScope.scope
            const win=scope.QsWindow.window
            const field=scope.children.length && findField(scope)
            if(!field || !win)return false
            const term=name==="quickSearch" ? "QuickGaming" : ({pt_BR:"jogos",es:"juegos"})[I18n.lang] || "games"
            if(field.text.toLowerCase()!==term.toLowerCase()) {
                if(Quickshell.env("QI_SURFACES").includes("keyNavMove")){
                    Controllers.method="keyboard"
                    if(!field.activeFocus || !term.toLowerCase().startsWith(field.text.toLowerCase()))return false
                    const key=term.toUpperCase().charCodeAt(field.text.length)
                    keyClick(key,field)
                } else field.text=term
                return false
            }
            const matches=Array.from(win.answers || []).filter(row=>row.name==="QuickGaming" && typeof row.execute==="function")
            if(!matches.length)console.log("App search",term,win.selectedAction,win.answers?.length,
                DesktopEntries.applications.values.filter(a=>a.name==="QuickGaming").map(a=>a.id))
            return matches.length===1
        }
        if(name==="quickSearchLaunch") {
            if(spotlightOpened && check("spotlight")){
                if(Quickshell.env("QI_SURFACES").includes("keyNavMove")){
                    const field=findField(Controllers.activeScope.scope)
                    if(keyStep!=="Launch" && keyClick(Qt.Key_Return,field))keyStep="Launch"
                } else input(0)
                return false
            }
            return !spotlightOpened && !gaming.startingConsole && gaming.immersive &&
                !!gaming.browser?.game && !gaming.browser.busy && !gaming.browser.games.some(g=>g.name==="QuickGaming")
        }
        if(name==="samplePhotos") {
            if(catalogPhotos) {
                ShellConfig.options.wallpaper.path=photos+"0.webp"
                ShellConfig.options.wallpaper.pathLight=photos+"0.webp"
                ShellConfig.options.wallpaper.pathDark=photos+"0.webp"
            }
            return catalogPhotos
        }
        if(name.startsWith("preset")){
            const p=gaming.padPanel,v=p?.studio?.presets
            if(!p)return false
            if(name==="presetOpen" && p.section==="device"){p.open("profiles");return false}
            if(name==="presetMenu" && p.studio?.mapping){
                p.padAction(1)
                return false
            }
            if(!v || !v.ready || v.waiting)return false
            const form=p.profiles
            const at=(level,id="")=>v.level===level && (!id || v.selected?.id===id) &&
                (v.decision || highlightVisible(v.surface))
            const focus=key=>{
                for(let n=0;n<v.surface.rows.length && key!==v.selected?.id;n++)p.padAction(12)
                return v.selected?.id===key
            }
            const run=key=>{
                if(!v.typing && !p.fileAction && axisAction!==name && focus(key)){
                    axisAction=name
                    p.padAction(0)
                }
            }
            const type=value=>{
                if(!v.editor || axisAction===name)return
                v.editor.field.text=value
                axisAction=name
                p.padAction(6)
            }
            const enterFile=path=>{
                if(p.filePicker){
                    p.filePicker.accepted(Quickshell.env("HOME")+"/"+path)
                    return
                }
            }
            if(name==="presetOpen")return v.initialized && !v.entries.length && at("","new")
            if(name==="presetKeys"){run("new");return v.field==="create" && !!v.editor}
            if(name==="presetType"){
                if(!v.editor)return false
                v.editor.field.text="Corrida"
                return v.editor.field.text==="Corrida" && !v.entries.length
            }
            if(name==="presetAdded"){
                type("Corrida")
                return v.entries.length===1 && v.chosen?.name==="Corrida" && at("","p-"+form.chosen)
            }
            if(name==="presetDetail"){run("p-"+form.chosen);return at("detail","use")}
            if(name==="presetUse"){
                run("use")
                return v.device.profile===form.chosen && v.device.override===form.chosen && at("detail","use")
            }
            if(name==="presetReset"){
                run("reset")
                return at("reset","cancel") && v.resetTarget===form.chosen && !Controllers.preview
            }
            if(name==="presetResetBack"){
                if(v.level==="reset")p.padAction(1)
                return at("detail","reset") && !Controllers.preview && v.device.profile===form.chosen
            }
            if(name==="presetMenu"){
                run("edit")
                return axisAction===name && p.studio?.presets===v && at("detail","edit")
            }
            if(name==="presetRename"){run("rename");return v.field==="rename" && v.editor?.field.text==="Corrida"}
            if(name==="presetNamed"){
                type("Estrada")
                return v.entries.length===1 && v.chosen?.name==="Estrada" && at("","p-"+form.chosen)
            }
            if(name==="presetDuplicate"){
                if(!v.level){p.padAction(0);return false}
                run("duplicate")
                return v.field==="duplicate" && !!v.editor
            }
            if(name==="presetCopy"){
                type("Exploração")
                return v.entries.length===2 && v.chosen?.name==="Exploração" && at("","p-"+form.chosen)
            }
            if(name==="presetList")return v.device.profile!==form.chosen && v.entries.length===2 && at("","p-"+form.chosen)
            if(name==="presetRules"){run("rules");return at("rules","manual") && Object.keys(v.rules).length===4}
            if(name==="presetGame"){run("game");return at("rule","target") && form.loaded && !!v.games.length}
            if(name==="presetTarget"){run("target");return v.level==="games" && !!v.selected?.game && highlightVisible(v.surface)}
            if(name==="presetPick"){
                if(v.level==="games"){p.padAction(0);return false}
                return at("rule","profile") && !!v.game?.uid && form.loaded && !form.assigned
            }
            if(name==="presetApply"){
                run("save")
                return axisAction===name && !v.waiting && form.loaded && form.assigned===form.chosen && !v.device.override
            }
            if(name==="presetClear"){run("clear");return at("clear","cancel")}
            if(name==="presetRemove"){
                run("erase")
                return at("rule","profile") && form.loaded && !form.assigned
            }
            if(name==="presetBack"){
                if(["rules","rule"].includes(v.level)){p.padAction(1);return false}
                run("p-"+form.chosen)
                return at("detail","use")
            }
            if(name==="presetExport"){run("export");return at("export","copy")}
            if(name==="presetPath"){run("copy");return p.filePicker?.filename==="Gamepad.json"}
            if(name==="presetSave"){
                if(p.filePicker){p.padAction(6);return false}
                if(p.controls.transferring || p.message!==I18n.tr("File processed"))return false
                if(v.level){p.padAction(1);return false}
                return at("","p-"+form.chosen)
            }
            if(name==="presetImport"){run("load");return !!p.filePicker && !p.filePicker.saving}
            if(name==="presetReview"){
                enterFile("Gamepad.json")
                return at("import","accept") && p.controls.importPreview?.name==="Exploração" && v.entries.length===2
            }
            if(name==="presetRefuse"){
                if(v.level){p.padAction(1);return false}
                return at("","load") && !p.controls.importPreview && v.entries.length===2
            }
            if(name==="presetInvalid"){
                run("load");enterFile("missing.json")
                return at("invalid","again") && !p.controls.importPreview && v.entries.length===2
            }
            if(name==="presetRetry"){run("again");return !!p.filePicker && !p.filePicker.saving}
            if(name==="presetAccept"){
                enterFile("Gamepad.json")
                return at("import","accept") && !p.controls.transferring
            }
            if(name==="presetAddedCopy"){
                run("accept")
                return v.entries.length===3 && v.entries.filter(p=>p.name==="Exploração").length===2 &&
                    !v.device.override && at("","p-"+form.chosen)
            }
            if(name==="presetDelete"){
                if(!v.level){p.padAction(0);return false}
                run("remove");return at("remove","cancel")
            }
            if(name==="presetCancel"){
                run("cancel")
                return at("detail","remove") && v.entries.length===3
            }
            if(name==="presetDeleted"){
                if(v.level==="detail"){p.padAction(0);return false}
                run("delete")
                return at("") && v.entries.length===2 && v.entries.some(p=>p.name==="Exploração")
            }
            return false
        }
        if(name.startsWith("steer")){
            const p=gaming.padPanel,studio=p?.studio,v=studio?.navigation,s=v?.surface
            if(!p || !studio || !p.activeClient)return false
            if(name==="steerOpen" && p.section==="device"){
                SettingsPreferences.accessibility.controllerNavigation=false
                p.open("navigation")
                return false
            }
            if(name==="steerReturn" && p.section==="buttons"){p.padAction(1);return false}
            const at=(level,id)=>v?.level===level && v.selected?.id===id && (s.centered || highlightVisible(s))
            const run=(id,code=0)=>{
                if(axisAction===name || !v?.connected)return
                for(let n=0;n<s.rows.length && v.selected?.id!==id;n++)p.padAction(12)
                if(v.selected?.id===id){axisAction=name;p.padAction(code)}
            }
            const back=(level,id)=>{
                if(axisAction!==name){axisAction=name;p.padAction(1)}
                return at(level,id)
            }
            const prefs=SettingsPreferences.accessibility
            if(name==="steerOpen")return v?.writable && !prefs.controllerNavigation && at("navigation","desktop")
            if(name==="steerDesktop" || name==="steerOff"){
                run("desktop")
                return axisAction===name && prefs.controllerNavigation===(name==="steerDesktop") && at("navigation","desktop")
            }
            if(name==="steerKeyboard"){run("keyboard");return at("keyboard","keyboardLang")}
            if(name==="steerLayout"){run("keyLayout",14);return prefs.gamingKeyLayout==="AZERTY" && at("keyboard","keyLayout")}
            if(name==="steerQwerty"){run("keyLayout",13);return prefs.gamingKeyLayout==="QWERTY"}
            if(name==="steerTest"){run("tryKeys");return !!v.editor?.field && !v.editor.field.text && Controllers.editingText}
            if(name==="steerWrite"){
                if(axisAction!==name){axisAction=name;p.padAction(0)}
                return v.editor?.field.text==="A"
            }
            if(name==="steerFinish"){
                if(v.typing){p.padAction(6);return false}
                return !v.editor && !Controllers.editingText && at("keyboard","tryKeys")
            }
            if(name==="steerKeysBack")return back("navigation","keyboard")
            if(name==="steerRepeat"){run("speed");return at("speed","repeatDelay")}
            if(name==="steerDelay" || name==="steerRestore"){
                run("repeatDelay",name==="steerDelay"?14:13)
                return at("speed","repeatDelay") && v.device.repeatDelay===(name==="steerDelay"?390:380)
            }
            if(name==="steerSpeedBack")return back("navigation","speed")
            if(name==="steerStyle"){run("prompts");return at("prompts","style.auto")}
            if(name==="steerXbox" || name==="steerAuto"){
                const value=name==="steerXbox"?"Xbox":"auto"
                run("style."+value)
                return prefs.gamingPromptFamily===value && at("prompts","style."+value)
            }
            if(name==="steerStyleBack")return back("navigation","prompts")
            if(name==="steerAccess"){
                // A pre-timing fixture can still render the optional controls.
                // Do not send new profile keys or simulate an acknowledgement.
                if(!v.timed && !Controllers.testRegistry){
                    const d=Object.assign({},v.device,{doubleTapMs:260,holdMs:560,sequential:false,doubleForHold:false})
                    Controllers.testRegistry={pads:[d],accessories:[d]}
                    return false
                }
                run("access")
                return at("access","oneHand")
            }
            if(name==="steerGestures"){run("gestures");return at("gestures","doubleTapMs")}
            if(name==="steerHand"){run("oneHand");return at("oneHand","bundle")}
            if(name==="steerHandExit")return back("gestures","oneHand")
            if(name==="steerReturnAccess"){
                if(v.level==="gestures"){p.padAction(1);return false}
                if(Controllers.testRegistry){Controllers.testRegistry=null;return false}
                return v.level==="access" && v.writable
            }
            if(name==="steerOne"){run("oneHand");return v.level==="oneHand" && v.writable}
            if(name==="steerModify" || name==="steerUndo"){
                run("sticky")
                return at("oneHand","sticky") && v.device.sticky===(name==="steerModify")
            }
            if(name==="steerMap"){run("buttons");return studio.mapping && !!studio.map}
            if(name==="steerReturn")return at("oneHand","buttons")
            if(name==="steerHandBack")return back("access","oneHand")
            if(name==="steerAccessBack")return back("navigation","access")
            if(name==="steerRecovery" || name==="steerAgain"){
                run("recovery")
                return at("recovery","back") && !Controllers.preview
            }
            if(name==="steerCancel"){run("back");return at("navigation","recovery") && !Controllers.preview}
            if(name==="steerTrial"){run("restore");return !!studio.trial && Controllers.preview===v.device.id}
            if(name==="steerDiscard"){
                if(studio.trial){p.padAction(1);return false}
                return !Controllers.preview && at("navigation","recovery")
            }
            if(name==="steerRoot")return at("navigation","recovery") && !Controllers.testRegistry
            return false
        }
        if(name.startsWith("diag")){
            const p=gaming.padPanel,v=p?.studio?.diagnosis
            if(!v || !v.connected || !p.activeClient)return false
            const focus=(key)=>{
                for(let n=0;n<v.rows.length && v.selected?.id!==key;n++)p.padAction(12)
                return v.selected?.id===key
            }
            const activate=key=>{
                if(axisAction!==name && focus(key)){
                    axisAction=name
                    p.padAction(0)
                }
            }
            const page=({diagHardware:"hardware",diagCaps:"caps",diagLive:"live",diagRoute:"route",
                        diagServices:"services",diagEvents:"events",diagReport:"report",diagPermissions:"permissions"})[name]
            if(page){
                if(v.level && v.level!==page){p.padAction(1);return false}
                if(!v.level){activate(page);return false}
                if(!highlightVisible(v))return false
                if(page==="hardware")return v.rows.find(r=>r.id==="guid")?.value===v.device.model
                if(page==="caps")return v.rows.find(r=>r.id==="touch")?.value==="2"
                if(page==="live")return v.rows.some(r=>r.id==="axis0" && !r.value.includes("—"))
                if(page==="route")return v.rows.some(r=>r.id==="route" && r.value===I18n.tr("test"))
                if(page==="events")return !Controllers.logging && v.backend.logging
                if(page==="permissions")return v.rows.some(r=>r.id==="denied" && r.value===String(Controllers.status.permissions))
                if(page==="report")return v.selected?.id==="save" && v.rows.filter(r=>r.value===I18n.tr("Excluded")).length===3
                return true
            }
            if(name==="diagConflict") {
                if(!Controllers.testRegistry) {
                    const copy=Object.assign({},v.device,{conflict:true,steam:true,origin:"Steam Input"})
                    Controllers.testRegistry={pads:[copy],accessories:[copy]}
                    return false
                }
                if(!p.studio.dialog)activate("explain")
                return p.studio.modal?.selected?.id==="keep" && !Controllers.eligible(v.device)
            }
            if(name==="diagKeep"){
                if(p.studio.dialog)p.padAction(0)
                Controllers.testRegistry=null
                return !p.studio.dialog && v.level==="route" && !v.shared
            }
            if(name==="diagGuid")return focus("guid") && v.description.includes(v.device.model)
            if(name==="diagProbe"){activate("probe");return v.backend.plumbing==="Unavailable"}
            if(name==="diagStart"){activate("record");return Controllers.logging && !!v.backend.recordingFor}
            if(name==="diagHistory")return Controllers.history.some(e=>e.button===2) &&
                v.rows.some(r=>r.id.startsWith("event") && r.label.includes(Controllers.nameFor(2)))
            if(name==="diagEnd"){
                if(v.level)p.padAction(1)
                return v.selected.id==="events" && !Controllers.logging && !Controllers.history.some(e=>e.button!==undefined)
            }
            if(name==="diagSave"){activate("save");return !!p.filePicker?.saving && p.filePicker.filename==="Quickintosh.json"}
            if(name==="diagRoot"){
                if(v.level)p.padAction(1)
                return !p.fileAction && v.selected.id==="report"
            }
            return false
        }
        if(name.startsWith("sensor")){
            const p=gaming.padPanel,ui=p?.studio,v=ui?.hardware
            if(!p?.activeClient || !ui || Controllers.remote!=="test")return false
            function run(key,code=0){
                if(!v?.available || axisAction===name)return
                for(let i=0;i<v.rows.length && v.selected?.id!==key;i++)Controllers.rawMove(12)
                if(v.selected?.id!==key || v.selected.disabled)return
                axisAction=name
                Controllers.rawMove(code)
            }
            const at=(level,key)=>v?.level===level && v.selected?.id===key &&
                (v.centered || highlightVisible(v))
            if(name==="sensorOpen"){
                if(p.section==="device"){p.open("motion");return false}
                return at("","read") && !v.reading && v.surfaceCount===2
            }
            if(name==="sensorRead")return v?.reading && v.device.motion && v.device.accelerometerActive
            if(name==="sensorLive")return Math.abs(Controllers.gyro[0]-.08)<.001 &&
                Math.abs(Controllers.accel[1]-9.81)<.01 && Controllers.touch.length===2 && !!v.readings.length
            if(name==="sensorData"){
                run("sensors")
                return at("sensors","read") && v.rows.find(r=>r.id==="gyro0")?.value.endsWith("rad/s") &&
                       v.rows.find(r=>r.id==="accel1")?.value.endsWith("m/s²")
            }
            if(name==="sensorPlot"){
                run("sensor",14)
                if(v?.sensor!=="accel")return false
                Controllers.accelSample(Controllers.accel)
                return v.readings.length>0 && at("sensors","sensor")
            }
            if(name==="sensorGyro"){
                if(v?.level==="sensors"){Controllers.rawMove(1);return false}
                run("gyro")
                return at("gyro","mode")
            }
            if(name==="sensorCursor"){
                run("mode",14)
                return v?.motion.mode==="cursor" && v.reading
            }
            if(name==="sensorHold"){
                run("hold",14)
                return v?.motion.hold===0 && v.reading
            }
            if(name==="sensorBias"){
                run("bias")
                return at("bias","sample") && !p.controls.sampling
            }
            if(name==="sensorMeasure")return p.controls.sampling && !Controllers.panelAxes && p.controls.samples.length===0
            if(name==="sensorReject")return !p.controls.sampling && v.calibrationResult==="failed" &&
                v.motion.bias.every(n=>!n) && at("bias","sample")
            if(name==="sensorRetry")return p.controls.sampling
            if(name==="sensorSamples"){
                if(axisAction!==name){
                    if(!p.controls.sampling)return false
                    axisAction=name
                    // Feed only the sensor stream through the private parser.
                    // A repeated frame number must not count as another sample.
                    const sample={type:"telemetry",version:1,id:Controllers.deviceId,axes:Controllers.axes,
                        adjusted:Controllers.adjusted,touch:Controllers.touch,accel:Controllers.accel,
                        gyro:[.08,-.02,.04]}
                    for(let i=0;i<39;i++){
                        sample.gyroFrame=500+i
                        Controllers.read(JSON.stringify(sample))
                        Controllers.read(JSON.stringify(sample))
                    }
                    if(!p.controls.sampling || p.controls.samples.length!==39)return false
                    sample.gyroFrame++
                    Controllers.read(JSON.stringify(sample))
                }
                return at("bias","return") &&
                    Math.abs(v.motion.bias[0]-.08)<.0001 && v.calibrationResult==="saved" && v.reading
            }
            if(name==="sensorDone")return at("gyro","bias") && v.reading
            if(name==="sensorBack"){
                if(v?.level==="gyro"){Controllers.rawMove(1);return false}
                return at("","gyro")
            }
            if(name==="sensorTouch"){
                run("touch")
                return at("touch","touchMode") && v.surfaceIndex===0 && Controllers.touch.length===2
            }
            if(name==="sensorSecond"){
                run("surface",14)
                return v?.surfaceIndex===1 && Controllers.touch.some(t=>t.pad===1 && t.finger===1)
            }
            if(name==="sensorPointer"){
                run("touchMode",14)
                return v.motion.touch==="cursor" && v.reading && v.surfaceIndex===1
            }
            if(name==="sensorGestures"){
                // Exercise the picker on older fixtures without writing a
                // profile unsupported by their daemon.
                if(!Controllers.status.motionOptions)
                    Controllers.status=Object.assign({},Controllers.status,{type:"snapshot",changed:0,motionOptions:true})
                run("gestures")
                return at("gestures","tap") && v.rows.length===6 && v.rows[1].value===I18n.tr("Disabled")
            }
            if(name==="sensorMap"){
                run("right")
                return at("gesture","14") && v.rows.some(r=>r.id==="-1") && !v.rows.some(r=>r.id==="103")
            }
            if(name==="sensorRoot"){
                if(v.level){Controllers.rawMove(1);return false}
                return at("","touch")
            }
            if(name==="sensorOff"){run("read");return !v.reading && !Controllers.gyro.length && !Controllers.accel.length}
            if(name==="sensorDevice" || name==="sensorReturn")return p.section==="device" && !v && !p.controls.reading
            if(name==="sensorLight"){
                if(p.section==="device"){p.open("lighting");return false}
                return v?.lighting && !v.controls.lightControl && !v.rows.some(r=>r.id==="color") && at("","return")
            }
            if(name==="sensorModels"){
                // An RGB-capable device for reviewing the selector only.
                // No hardware light command is sent from this fixture.
                if(p.section==="device"){
                    const d=Object.assign({},Controllers.pad,{family:"PlayStation",layout:"dualsense",name:"DualSense",
                        reversibleRGB:true,reversiblePlayer:true,lightOptions:true,batteryLight:true,led:true,playerLed:true,ledAccepted:false,
                        lighting:{mode:"color",color:"#308dff",brightness:70,indicators:true,lowBattery:true}})
                    Controllers.testRegistry={pads:[d],accessories:[d]}
                    p.open("lighting")
                    return false
                }
                return v?.lighting && at("","allow") && v.rows.find(r=>r.id==="status").value===I18n.tr("Unconfirmed") &&
                    v.rows.some(r=>r.id==="indicators" && r.toggle) && v.rows.some(r=>r.id==="lowBattery" && r.toggle)
            }
            if(name==="sensorPalette"){
                if(!v.paletteOpen)run("color")
                if(!v.paletteOpen)return false
                if(!v.colorIndex)Controllers.rawMove(14)
                return v.colorIndex===1 && v.pickedColor===v.colors[1] && v.light.color===v.colors[0]
            }
            if(name==="sensorCancel")return at("","color") && v.light.color===v.colors[0]
            if(name==="sensorCustom"){
                if(!v.paletteOpen){
                    const d=Object.assign({},Controllers.pad,{lighting:{mode:"color",color:"#2300AF",brightness:65}})
                    Controllers.testRegistry={pads:[d],accessories:[d]}
                    run("color")
                }
                if(!v.paletteOpen || v.pickedColor!=="#2300af" || v.description!=="#2300AF")return false
                Controllers.rawMove(1)
                return !v.paletteOpen && v.light.color==="#2300AF"
            }
            if(name==="sensorEnd"){
                if(p.section==="lighting"){Controllers.rawMove(1);return false}
                if(Controllers.testRegistry)Controllers.testRegistry=null
                return p.section==="device" && !v
            }
            return false
        }
        if(name.startsWith("axis")) {
            const p=gaming.padPanel
            const ui=p?.studio
            if(!ui || !p.activeClient || Controllers.remote!=="test")return false
            if(name==="axisOpen" && p.section==="device") {p.open("test");return false}
            const v=ui.tuning
            if(!v || (!v.activePad && !ui.trial) || !v.device || v.instance!==Controllers.deviceId)return false
            const at=(level,key)=>v.level===level && v.selected?.id===key && !v.busy &&
                (v.centered || highlightVisible(v))
            const invoke=(id,code=0)=>{
                if(axisAction===name)return
                if(!v.ready || !v.rows.some(row=>row.id===id && !row.disabled))return
                for(let j=0;j<v.rows.length && v.selected?.id!==id;j++)Controllers.rawMove(12)
                if(v.selected?.id!==id)return
                axisAction=name
                Controllers.rawMove(code)
            }
            const back=()=>{
                if(axisAction===name)return
                axisAction=name
                Controllers.rawMove(1)
            }
            const stick=v.tester.tuning[0]
            const second=v.tester.tuning[1]
            if(name==="axisOpen")return at("","stick0") && v.sticks.length===2 && v.triggers.length===2 &&
                !v.history.length && Controllers.axes.length===6
            if(name==="axisLeft")return at("axis","zones") && !Controllers.panelAxes
            if(name==="axisZones")return at("zones","radial")
            if(name==="axisInner"){invoke("inner",14);return at("zones","inner") && stick.inner===1 && !second.inner}
            if(name==="axisLimit"){invoke("outer",13);return at("zones","outer") && stick.outer===1 && !second.outer}
            if(name==="axisRadial"){invoke("radial");return at("zones","radial") && stick.radial && !second.radial}
            if(name==="axisBackLeft" || name==="axisCurveBack"){back();return v.level==="axis" && v.group===0 && highlightVisible(v)}
            if(name==="axisGain"){invoke("gain",14);return at("axis","gain") && stick.gain===101 && second.gain===100}
            if(name==="axisCurve"){invoke("curve");return at("curve","shape") && v.rows.length===2}
            if(name==="axisExponential"){invoke("shape",14);return stick.exponential && !second.exponential}
            if(name==="axisCustom"){invoke("shape",14);return !stick.exponential && stick.custom && v.rows.length===5}
            if(name==="axisPoint"){invoke("point0",13);return at("curve","point0") && stick.points[0]===24 && second.points[0]===25}
            if(name==="axisCompare"){invoke("compare");return at("compare","zones") && v.history.length===2}
            if(name==="axisLive")return v.level==="compare" && Controllers.axes[1]<-.9 && Controllers.axes[2]>.7 &&
                Controllers.adjusted[1]<-.9 && v.selected.id==="zones" && !Controllers.panelAxes
            if(name==="axisRest")return !Controllers.axes.some(a=>Math.abs(a)>.001) && !Controllers.panelAxes
            if(name==="axisBackRoot"){back();return at("","stick0") && Controllers.panelAxes}
            if(name==="axisTriggers"){invoke("triggers");return at("triggers","axis2")}
            if(name==="axisLT")return at("trigger","inner") && v.group===2
            if(name==="axisLower"){invoke("inner",14);return v.reading.inner===1 && !v.tester.tuning[3].inner && stick.custom}
            if(name==="axisTriggersBack"){back();return at("triggers","axis2")}
            if(name==="axisTriggerStart"){invoke("calibrate");return v.triggerTest && at("neutral","measure")}
            if(name==="axisTriggerRange"){invoke("measure");return v.centre.length===6 && at("range","cancel") && !v.complete}
            if(name==="axisTriggerIncomplete")return v.positive[5]>.9 && !v.complete && v.rows[0].disabled && !v.positive[4]
            // The installed SDL fixture has no command for LT or negative X.
            // Feed those samples only into the private QML process. The real
            // manager still validates, persists and returns the measured values.
            if(name==="axisTriggerReview"){
                if(v.travel && !v.complete){
                    const old=Controllers.axes
                    Controllers.axes=[0,0,0,0,.89,0];v.sample()
                    Controllers.axes=old
                }
                invoke("review")
                return at("review","apply") && v.complete
            }
            if(name==="axisTriggerSave"){
                invoke("apply")
                return at("triggers","calibrate") && v.limits.reach[4]===.89 && v.limits.reach[5]>.9 &&
                    v.limits.reach.slice(0,4).every(x=>x===1)
            }
            if(name==="axisToRoot"){back();return at("","triggers")}
            if(name==="axisDrift"){invoke("drift");return v.level==="drift" && v.testing && v.samples>0}
            if(name==="axisOffset")return !v.testing && v.samples===60 && !v.drift.some(v=>v>.001)
            if(name==="axisCircle"){invoke("circles");return v.level==="circles" && !v.coverage(0)}
            if(name==="axisTrace"){
                const old=Controllers.axes
                for(let i=0;i<32;i++){
                    const a=(i+.5)*Math.PI/16
                    const x=.97*Math.cos(a),y=.97*Math.sin(a)
                    Controllers.axes=[x,y,-x,-y,0,0]
                    v.sample()
                }
                Controllers.axes=old
                return v.coverage(0)===32 && v.coverage(1)===32
            }
            if(name==="axisRetry"){invoke("again");return !v.coverage(0) && !v.coverage(1) && v.testing}
            if(name==="axisDriftBack"){back();return at("drift","circles")}
            if(name==="axisDriftExit"){back();return at("","drift") && !v.testing}
            if(name==="axisRestCal"){invoke("calibrate");return at("neutral","measure") && !v.triggerTest}
            if(name==="axisUnstable"){
                if(axisAction!==name)Controllers.axes=[.4,0,0,0,0,0]
                invoke("measure")
                return v.unstable && !v.settling && at("neutral","measure") && !v.centre.length
            }
            if(name==="axisRetryCenter"){
                if(axisAction!==name)Controllers.axes=[.01,0,0,0,0,0]
                invoke("measure")
                return at("range","cancel") && !v.unstable && !v.complete && Math.abs(v.centre[0]-.01)<.001
            }
            if(name==="axisStops"){
                Controllers.axes=[.95,.97,.92,.91,0,0]
                v.sample()
                Controllers.axes=[-.93,-.9,-.9,0,0,0]
                v.sample()
                return !v.complete && v.rows[0].disabled && at("range","cancel")
            }
            if(name==="axisNoApply"){
                v.command(0,0)
                return !v.complete && v.travel && !v.limits.center[0]
            }
            if(name==="axisAll"){
                if(v.travel){
                    Controllers.axes=[-.93,-.9,-.9,-.92,0,0]
                    v.sample()
                    Controllers.axes=[0,0,0,0,0,0]
                }
                invoke("review")
                return at("review","apply") && v.complete
            }
            if(name==="axisSaved"){
                invoke("apply")
                return at("","calibrate") && Math.abs(v.limits.center[0]-.01)<.001 &&
                    Math.abs(v.limits.reach[0]-.94)<.001 && v.limits.reach[4]===.89 && stick.custom
            }
            if(name==="axisReset"){invoke("restore");return at("restore","cancel")}
            if(name==="axisPreview"){
                if(v.level==="restore")invoke("applyReset")
                return !!Controllers.preview && ui.trial?.selected?.id==="save" && !stick.custom
            }
            if(name==="axisDiscard")return !Controllers.preview && stick.custom && at("","restore")
            if(name==="axisFeedback")return v.sound && at("","allow") && !Controllers.muted
            if(name==="axisMuted"){invoke("allow");return Controllers.muted && !v.canPulse && v.rows.find(r=>r.id==="master").disabled}
            if(name==="axisEnabled"){invoke("allow");return !Controllers.muted && v.canPulse}
            if(name==="axisGlobal"){invoke("master",13);return at("","master") && Controllers.masterVibration===99}
            if(name==="axisPower"){invoke("power",13);return at("","power") && v.device.vibration===59}
            if(name==="axisHaptic"){invoke("feedback");return at("","feedback") && v.device.haptic}
            if(name==="axisMotorList"){invoke("motors");return at("motors","low") && v.device.triggerRumble}
            if(name==="axisPulse")return pulseReplies===1 && !Controllers.pressed[0]
            if(name==="axisStop"){
                if(!stopReplies || v.motor || v.requestedMotor)return false
                if(v.selected.id!=="leftTrigger")Controllers.rawMove(12)
                return at("motors","leftTrigger")
            }
            if(name==="axisTriggerPulse")return pulseReplies===2 && !Controllers.pressed[0]
            if(name==="axisTriggerStop")return stopReplies===2 && !v.motor && !v.requestedMotor
            if(name==="axisMotorBack"){back();return at("","motors")}
            return false
        }
        if(name.startsWith("padUi")) {
            const p=gaming.padPanel
            const ui=p?.studio
            const nav=p?.navigator
            if(name==="padUiClose")return !p && !Controllers.consolePanel && !!gaming.browser?.settingsOpen
            if(name==="padUiOpen" && !p){if(gaming.browser?.settingsOpen)input(0);return false}
            if(!p || !ui || Controllers.remote!=="test")return false
            if(name==="padUiOpen" || name==="padUiHome")return !!ui.lobby?.device
            if(name==="padUiDevice" || name==="padUiSave")return p.section==="device" && nav.current?.label==="General"
            const steps=["padUiSetup","padUiLayout","padUiTest","padUiSticks","padUiTriggers","padUiFeedback","padUiPreset","padUiDesktop","padUiReview"]
            if(steps.includes(name)) {
                if(name==="padUiSticks" && p.assistant.testingButtons)Controllers.rawMove(6)
                if(name==="padUiSticks" && !p.assistant.neutral)return false
                return ui.setup && p.assistant.step===steps.indexOf(name)
            }
            if(name==="padUiExit"){
                if(!ui.dialog){p.padAction(6);return false}
                return ui.modal?.centered && ui.modal.selected?.id==="stay" && !p.assistant.travel.measured.length
            }
            if(name==="padUiStay"){
                if(ui.modal){p.padAction(0);return false}
                return ui.setup && p.assistant.step===8 && !p.assistant.submitting && !p.assistant.travel.result(p.device.calibration)
            }
            if(name==="padUiButtons")return ui.mapping && p.button===0
            if(name==="padUiEdit") {
                if(!ui.editing || !nav.current)return false
                const target=nav.targets().find(t=>t.label==="Action")
                return !!target && nav.select(target)
            }
            if(["padUiChord","padUiLayer","padUiModifier","padUiLayerReady","padUiLayerTest","padUiLayerBack","padUiNormal"].includes(name)){
                const editor=p.editor
                const choose=(label,index)=>{
                    if(axisAction===name || !ui.editing || Controllers.preview)return
                    const row=nav.targets().find(t=>t.label===label)
                    if(!row || !row.available || !nav.select(row))return
                    p.padAction(0)
                    if(!ui.modal || ui.dialog?.row!==row)return
                    for(let i=0;i<ui.modal.rows.length && ui.modal.index!==index;i++)p.padAction(12)
                    if(ui.modal.index===index){axisAction=name;p.padAction(0)}
                }
                if(name==="padUiChord") {
                    choose("Gesture",4)
                    return editor.gesture==="chord" && editor.prefix===9 && editor.canAssign
                }
                if(name==="padUiLayer") {
                    choose("Gesture",3)
                    return editor.gesture==="layer" && !editor.canAssign && editor.prefix===-1 &&
                        !editor.freeModifiers.includes(5) && !editor.freeModifiers.includes(p.button)
                }
                if(name==="padUiModifier"){
                    if(!ui.modal) {
                        const row=nav.targets().find(t=>t.label==="Layer modifier")
                        if(row && nav.select(row))p.padAction(0)
                    }
                    if(!ui.modal || !ui.dialog?.pair)return false
                    const i=editor.freeModifiers.indexOf(10)+1
                    if(i>0 && ui.modal.index!==i){p.padAction(12);return false}
                    return i>0 && editor.pendingModifier===-1
                }
                if(name==="padUiLayerReady"){
                    if(ui.modal)p.padAction(0)
                    return editor.prefix===10 && editor.canAssign && !Controllers.preview && !editor.bindings[10]
                }
                if(name==="padUiLayerTest"){
                    choose("Action",editor.semantic.findIndex(v=>v[0]===3))
                    return !!Controllers.preview && !!ui.trial && editor.bindings[10]?.tap===103 && editor.rule.layer===3
                }
                if(name==="padUiLayerBack"){
                    if(ui.trial){p.padAction(1);return false}
                    return !editor.bindings[10] && editor.rule.layer===undefined && !Controllers.preview
                }
                choose("Gesture",0)
                const action=nav.targets().find(t=>t.label==="Action")
                return editor.gesture==="tap" && !!action && nav.select(action)
            }
            if(name==="padUiContext")return ui.modal?.selected?.code===2
            if(name==="padUiBind")return !!ui.dialog && ui.dialog.actions && ui.modal?.selected?.code===0 &&
                ui.modal.selected.value===I18n.tr("In use") &&
                (Controllers.status.lastAction>=120?ui.modal.rows[2].code===114:!ui.modal.rows.some(row=>row.code>113))
            if(name==="padUiPreview")return !!Controllers.preview && ui.trial?.selected?.id==="save" &&
                ui.trial.seconds>0 && ui.trial.seconds<=15 && p.editor.output===2
            if(name==="padUiExpired")return !Controllers.preview && ui.restored && ui.trial?.selected?.id==="edit" &&
                p.editor.output===0
            if(name==="padUiResume")return !Controllers.preview && !ui.trial && ui.editing && nav.current?.label==="Action"
            if(name==="padUiDiscard")return !Controllers.preview && p.editor.output===0 && nav.current?.label==="Action"
            if(name==="padUiKeep")return !Controllers.preview && p.editor.output===2 && nav.current?.label==="Action"
            if(name==="padUiMap")return ui.mapping && ui.map.output===I18n.tr("Context action") &&
                Controllers.promptButton(Controllers.pad,0)===0 && Controllers.physicalFor(Controllers.pad,0)!==0
            if(name==="padUiProfile") {
                if(ui.mapping){Controllers.rawMove(9);return false}
                return p.section==="profiles" && p.profiles.ready && ui.presets?.selected?.id==="new"
            }
            if(name==="padUiWrite")return ui.presets?.field==="create" && !!ui.presets?.editor
            if(name==="padUiSubmit") {
                if(!ui.presets?.editor)return false
                if(!ui.presets.editor.field.text)Controllers.rawMove(0)
                return Controllers.editingText && ui.presets.editor.field.text==="A"
            }
            if(name==="padUiCreated"){
                if(ui.presets?.typing){Controllers.rawMove(6);return false}
                return p.profiles.hasProfiles && Controllers.profiles.some(t=>t.name==="A" && ui.presets?.selected?.id==="p-"+t.id)
            }
            if(name==="padUiReport"){
                if(p.section==="device")p.open("advanced")
                return p.section==="advanced" && ui.diagnosis?.selected?.id==="hardware" && highlightVisible(ui.diagnosis)
            }
            if(name==="padUiBack")return p.section==="device"
        }
        if(name.startsWith("join")) {
            const p=gaming.padPanel,ui=p?.studio,s=ui?.pairing
            if(!p || !ui || Controllers.remote!=="test")return false
            const step=(id,code=0)=>{
                if(!s || axisAction===name || !s.rows.some(r=>r.id===id && !r.disabled))return
                for(let i=0;i<s.rows.length && s.selected?.id!==id;i++)p.padAction(12)
                if(s.selected?.id===id){axisAction=name;p.padAction(code)}
            }
            const general=row=>{
                const target=p.navigator.targets().find(t=>t.label===row)
                if(!target || axisAction===name)return
                if(p.navigator.select(target)){axisAction=name;p.padAction(0)}
            }
            if(name==="joinIdentify")return ui.dialog?.identify && ui.dialog.answered && ui.modal?.selected?.id==="done" && !ui.modal.rows[1].disabled
            if(name==="joinClose")return !!ui.lobby && !ui.dialog
            if(name==="joinEmpty"){
                if(!Controllers.testRegistry)Controllers.testRegistry={pads:[],accessories:[]}
                return s?.empty && s.selected?.id==="scan"
            }
            if(name==="joinEmptyScan"){
                if(s?.empty && BluetoothState.enabled)step("scan")
                return p.section==="pair" && s?.level==="nearby" && s.devices.length===1 && BluetoothState.viewers===1
            }
            if(name==="joinCancelScan"){
                if(s?.level==="nearby" || p.section==="pair"){p.padAction(1);return false}
                return s?.empty && !s.level && !BluetoothState.viewers && !BluetoothState.isScanning
            }
            if(name==="joinBack"){
                Controllers.testRegistry=null
                return !!ui.lobby?.device && !!BluetoothState.adapter && BluetoothState.enabled
            }
            if(name==="joinRoot")return p.section==="pair" && s?.selected?.id==="scan" && !s.level
            if(name==="joinHelp"){step("help");return s?.level==="help" && s.guide==="dualsense"}
            if(name==="joinModels"){step("models");return s?.level==="models" && s.rows.length>=4}
            if(name==="joinXbox"){step("xbox");return s?.level==="help" && s.guide==="xbox"}
            if(name==="joinRootBack"){
                if(s?.level==="help")p.padAction(1)
                return !!s && !s.level && !BluetoothState.viewers
            }
            if(name==="joinSearch"){
                step("scan")
                return s?.level==="nearby" && s.devices.length===1 && s.devices[0].name==="DualSense" && BluetoothState.viewers===1
            }
            if(name==="joinConfirm"){
                if(s?.level==="nearby" && s.devices.length===1)step("peer-"+s.devices[0].address)
                return s?.level==="confirm" && s.peer?.name==="DualSense" && !s.peer.paired && s.selected?.id==="back"
            }
            if(name==="joinWait"){
                if(s?.level==="confirm")step("confirm")
                return s?.level==="waiting" && s.peer?.connected && s.peer.paired && !s.joined
            }
            if(name==="joinDevice"){
                if(s?.level==="waiting" && !Controllers.testRegistry){
                    const pad=Object.assign({},Controllers.backendDevices[0],{name:"DualSense",layout:"dualsense",
                        connection:"Bluetooth",family:"PlayStation",link:Qt.md5(Controllers.prefix+"020000001001"),battery:84})
                    Controllers.testRegistry={pads:[pad],accessories:[pad]}
                    Controllers.accessory(pad,true)
                    return false
                }
                return s?.level==="connected" && s.joined?.name==="DualSense" && !BluetoothState.viewers
            }
            if(name==="joinEdit"){
                if(s?.level==="connected")step("configure")
                return p.section==="device" && p.navigator.current?.label==="General"
            }
            if(name==="joinGeneral"){
                if(p.section==="device")p.padAction(0)
                return p.section==="general" && ui.paired?.name==="DualSense" && !!p.navigator.current
            }
            if(name==="joinDetach"){general("Disconnect");return ui.modal?.selected?.id==="back" && ui.paired?.connected}
            if(name==="joinKeep"){
                if(ui.dialog)p.padAction(1)
                return !ui.dialog && ui.paired?.connected && p.navigator.current?.label==="Disconnect"
            }
            if(name==="joinDisconnect"){
                if(!ui.dialog)general("Disconnect")
                if(ui.modal?.selected?.id==="back")p.padAction(14)
                if(ui.modal?.selected?.id==="detach")p.padAction(0)
                return axisAction===name && !ui.dialog && !ui.paired
            }
            if(name==="joinDone"){
                Controllers.testRegistry=null
                return p.section==="general" && BluetoothState.devices.some(d=>d.name==="DualSense" && d.paired && !d.connected)
            }
            if(name==="joinReturn"){
                if(p.section==="general"){p.padAction(1);return false}
                return p.section==="device" && !!p.navigator.current
            }
            if(name==="joinHome")return !!ui.lobby && p.overview
        }
        if(name.startsWith("deck")) {
            const p=gaming.padPanel
            const ui=p?.studio
            const lobby=ui?.lobby
            const nav=p?.navigator
            if(name==="deckShow") {
                if(Controllers.backendDevices.length!==4)return false
                const samples=[["dualsense","DualSense","PlayStation","Bluetooth",84],["xbox","Xbox Wireless Controller","Xbox","USB",-1],
                    ["switch","Switch Pro Controller","Nintendo","Bluetooth",15],["xbox360","Xbox 360","Xbox","USB",-1]]
                const pads=Controllers.backendDevices.map((d,i)=>Object.assign({},d,
                    {layout:samples[i][0],name:samples[i][1],family:samples[i][2],connection:samples[i][3],player:i+1,
                     charging:i===1,battery:samples[i][4],gyro:i===0,led:i===0,rumble:true,mapped:true}))
                Controllers.testRegistry={pads:pads,accessories:pads}
                Controllers.method="controller"
                return !!gaming.browser?.settingsOpen
            }
            if(name==="deckClose")return !p && !!gaming.browser?.settingsOpen && !Controllers.consolePanel
            if(name==="deckOpen" && !p) {if(gaming.browser?.settingsOpen)input(0);return false}
            if(!ui || Controllers.remote!=="test" || p!==Controllers.consolePanel || p.width!==ui.width || p.height!==ui.height)return false
            if(name==="deckOpen")return !!p.overview && lobby?.devices.length===4 && lobby.device?.player===1
            if(name==="deckOrder")return lobby?.order && lobby.origin?.player===1 && lobby.device?.player===2
            if(name==="deckSwap")return ui.modal?.centered && ui.dialog?.valid() && ui.modal.selected?.id==="swap"
            if(name==="deckSwapStale") {
                if(axisAction!==name){
                    const pads=Controllers.devices.slice()
                    const third=pads[2]
                    pads[2]=Object.assign({},third,{player:2})
                    pads[1]=Object.assign({},pads[1],{player:3})
                    axisAction=name
                    Controllers.testRegistry={pads:pads,accessories:pads}
                    return false
                }
                if(ui.dialog)return false
                const pads=Controllers.devices.map((d,i)=>Object.assign({},d,{player:i+1}))
                Controllers.testRegistry={pads:pads,accessories:pads}
                return !!lobby?.order && lobby?.device?.player===2
            }
            if(name==="deckTransfer") {
                if(lobby?.driver && !ui.dialog && axisAction!==name) {
                    axisAction=name
                    lobby.current=lobby.devices[1].id
                    p.padAction(0)
                }
                return !!ui.modal?.centered && ui.dialog?.valid() && ui.modal.selected?.id==="pass"
            }
            if(name==="deckTransferBack")return !ui.dialog && lobby?.driver && Controllers.captain!==lobby.device.id
            if(name==="deckDriver") {
                if(lobby && !lobby.mode)Controllers.rawMove(9)
                return !!lobby?.driver
            }
            if(name==="deckDriverBack") {
                if(lobby?.driver) {
                    lobby.current=lobby.devices[0].id
                    Controllers.rawMove(1)
                }
                return !!lobby && !lobby.mode
            }
            if(name==="deckPair")return p.section==="pair" && ui.pairing?.selected?.id==="scan"
            if(["deckOrderBack","deckReturn","deckHome"].includes(name))return !!lobby && !lobby.mode && lobby.device?.player===1
            if(name==="deckSetupClose" && ui.modal) {
                if(ui.modal.selected?.id==="stay")p.padAction(14)
                if(ui.modal?.selected?.id==="discard")p.padAction(0)
                return false
            }
            if(name==="deckDetails" || name==="deckSetupClose")return p.section==="device" && nav.current?.label==="General" && !ui.dialog
            if(name==="deckButtons")return ui.mapping && p.button===0
            if(name==="deckEdit")return ui.editing && nav.current?.label==="Physical input"
            if(name==="deckChoose" || name==="deckPlayerList")return !!ui.modal && ui.modal.rows.length>=4
            if(name==="deckGesture")return ui.modal?.title===I18n.tr("Gesture") && ui.modal.rows.length===5 && ui.modal.selected.value===I18n.tr("In use")
            if(name==="deckGestureBack")return ui.editing && !ui.dialog && nav.current?.label==="Gesture"
            if(name==="deckCancel")return ui.editing && !ui.dialog && nav.current?.kind==="choice"
            if(name==="deckEditBack")return ui.mapping && !ui.editing
            if(name==="deckSense")return ui.mapping && p.button===2 && !p.capture
            if(name==="deckAxis")return p.section==="test" && ui.tuning?.selected?.id==="stick0"
            if(name==="deckFeedback")return p.section==="feedback" && ui.tuning?.selected?.id==="allow"
            if(name==="deckProfiles")return p.section==="profiles" && !!ui.presets?.selected
            if(name==="deckDevice") {
                if(p.section!=="device")return false
                if(nav.current?.label==="Buttons")Controllers.rawMove(11)
                return nav.current?.label==="General"
            }
            if(name==="deckSetup" || name==="deckSetupBack")return ui.setup && p.assistant.step===0
            if(name==="deckFormat")return ui.setup && p.assistant.step===1
            if(name==="deckDraft") {
                if(!ui.picker && axisAction!==name){
                    p.padAction(2)
                    axisAction=name
                    return false
                }
                if(ui.models?.selected==="dualsense")p.padAction(14)
                if(ui.models?.selected==="xbox")p.padAction(0)
                return !ui.picker && p.assistant.hasChanges && ui.device.layout==="dualsense" &&
                    Controllers.layouts[p.assistant.layoutIndex][0]==="xbox"
            }
            if(name==="deckDiscard")return ui.modal?.selected?.id==="stay" && p.assistant.hasChanges
            if(name==="deckGeneral")return p.section==="general" && nav.current?.label==="Name" && !ui.paired
            if(name==="deckRename"){
                if(!p.typing && nav.current?.label==="Name")p.padAction(0)
                if(!p.textEditor || !p.typing?.rename || !p.textEditor.consoleForm)return false
                p.textEditor.field.text="DualSense da sala"
                return p.textEditor.field.text==="DualSense da sala" && p.device.name==="DualSense"
            }
            if(name==="deckRenameBack"){
                if(p.typing){p.padAction(1);return false}
                if(p.section!=="general" || p.device.name!=="DualSense")return false
                const target=nav.targets().find(t=>t.label==="Player number")
                return !!target && nav.select(target)
            }
            if(name==="deckListBack")return !ui.dialog && nav.current?.label==="Player number"
            if(name==="deckLayout") {
                const target=nav.targets().find(t=>t.label==="Controller layout")
                return !!target && nav.select(target)
            }
            if(["deckModels","deckModelsNext","deckModelsLast"].includes(name)) {
                const models=ui.models
                const page=["deckModels","deckModelsNext","deckModelsLast"].indexOf(name)
                return !!models && models.page===page && models.current===page*models.capacity &&
                    new Set(models.catalog).size===24 && models.catalog.every(key=>Controllers.layouts.some(r=>r[0]===key)) &&
                    (models.pages!==3 || models.selected===["dualsense","adaptive","gamecube"][page])
            }
            if(name==="deckModelsCancel")return !ui.picker && nav.current?.label==="Controller layout" && ui.device.layout==="dualsense"
            if(name==="deckParent")return p.section==="device" && nav.current?.label==="General"
            if(name==="deckUnplug") {
                if(Controllers.backendDevices.length!==3)return false
                Controllers.testRegistry=null
                return lobby?.devices.length===3 && !!lobby.device
            }
        }
        if(name.startsWith("studio")) {
            const keys={studio360:"xbox360",studioOne:"xboxOne",studioPS3:"dualshock3",studioPS4:"dualshock",studioXbox:"xbox",studioDual:"dualsense",studioElite:"elite",studioEdge:"edge"}
            const titles={xbox360:"Xbox 360 Wireless Controller",xboxOne:"Xbox One Wireless Controller",dualshock3:"DualShock 3",dualshock:"DualShock 4",xbox:"Xbox Wireless Controller",dualsense:"DualSense",edge:"DualSense Edge",elite:"Xbox Elite Series 2"}
            if(name==="studioDark" || name==="studioLight") {
                ShellConfig.options.appearance.mode=name==="studioDark" ? "dark":"light"
                return Theme.isLight===(name==="studioLight")
            }
            if(name==="studioClose") {
                Controllers.testRegistry=null
                if(gaming.immersive) {
                    if(gaming.padPanel) {Controllers.popPage();return false}
                    return !!gaming.browser?.settingsOpen
                }
                Controllers.open("")
                return true
            }
            const layout=keys[name] || name.split("studioLayout_")[1]
            const visual=Controllers.layouts.find(r=>r[0]===layout)
            if(!layout || !visual || !Controllers.backendDevices.length)return false
            if(Controllers.page!=="controllers") {Controllers.open("controllers");return false}
            const page=gaming.padPanel
            if(!page || Controllers.remote!=="test")return false
            const ps=visual[2]==="PlayStation"
            const joy=layout==="joyLeft" || layout==="joyRight"
            const touch=ps && !["access","dualshock3"].includes(layout)
            const inputs=({joyLeft:[0,1,2,3,5,6,7,9,10,17,19],joyRight:[0,1,2,3,5,6,7,9,10,16,18],gamecube:[0,1,2,3,6,10,11,12,13,14,22,23],steam:[0,1,2,3,4,5,6,7,9,10,16,17],adaptive:[0,1,4,5,6,11,12,13,14],access:[0,1,2,3,5,6,7],arcade:[0,1,2,3,4,5,6,9,10,11,12,13,14],wheel:[0,1,2,3,5,7,8,11,12,13,14],joystick:[0,1,2,3,4,6,7]})[layout]
            const standard=Array.from({length:layout==="elite"?20:["xbox360","xboxOne","dualshock3","dualshock","f310"].includes(layout)?15:16},(_,i)=>i)
            if(Controllers.pad?.layout!==layout) {
                const product=Object.assign({},Controllers.backendDevices[0],
                    {name:titles[layout]||visual[1],player:1,layout:layout,family:visual[2],battery:84,charging:false,
                     accelerometer:ps,gyro:ps,led:ps,playerLed:ps,connection:layout==="xbox360"?"Wireless receiver":"Bluetooth",touchpads:touch?1:layout==="steam"?2:0,rumble:true,
                     buttons:inputs || standard.concat(touch?[20]:[]).concat(layout==="edge"?[21,22]:layout==="switch2"?[21]:[]),
                     axes:joy||layout==="access"||layout==="joystick"?[0,1]:layout==="arcade"?[4,5]:layout==="adaptive"?[]:layout==="steam"?[0,1,4,5]:[0,1,2,3,4,5]})
                Controllers.testRegistry=({pads:[product],accessories:[product]})
                Controllers.method="controller"
                page.button=0
                if(page.section==="overview")page.select(product.id)
                page.open("buttons")
                return false
            }
            const photo=page.photo
            if(gaming.immersive && (!page.consoleMode || !page.studio?.mapping))return false
            if(page.section!=="buttons" || !photo || photo.layout!==layout || !photo.loaded || photo.markers.count<1) return false
            const labels=[]
            for(let n=0;n<photo.markers.count;n++) {
                const region=photo.markers.itemAt(n)
                if(!region || !isFinite(region.cx) || !isFinite(region.cy) || region.cx<0 || region.cy<0 ||
                    region.cx>photo.width || region.cy>photo.height) return false
                if(!region.showLabel || !gaming.immersive)continue
                const tag=region.callout
                if(!tag || !tag.visible || tag.width<=0 || tag.height<=0)return false
                const r=tag.mapToItem(photo,0,0,tag.width,tag.height)
                const box={left:r.x,top:r.y,right:r.x+r.width,bottom:r.y+r.height}
                if(![box.left,box.top,box.right,box.bottom].every(Number.isFinite) ||
                    box.left<-1 || box.right>photo.width+1 || box.top<-1 || box.bottom>photo.height+1 ||
                    (box.right>photo.photoX && box.left<photo.photoX+photo.photoWidth) ||
                    labels.some(r=>r.left<box.right && r.right>box.left && r.bottom>box.top && r.top<box.bottom)) {
                    console.warn("Photo label bounds",layout,region.code,box,photo.width,photo.height)
                    return false
                }
                labels.push(box)
            }
            return true
        }
        if(name.startsWith("profile")) {
            const page=gaming.padPanel
            if(!page || !Controllers.pad || Controllers.remote!=="test" || Controllers.busy)return false
            const form=page.profiles
            if(name==="profileEmpty") {
                if(page.section==="overview")page.select(Controllers.deviceId)
                if(page.section!=="profiles")page.open("profiles")
                return form.ready && !form.hasProfiles && form.tab===0
            }
            if(!form.ready || page.section!=="profiles")return false
            if(name==="profileDraft") {
                const field=page.navigator.targets().find(x=>x instanceof TextInput)
                if(!field || !page.navigator.select(field))return false
                field.insert(0,"Sala")
                Controllers.send({type:"snapshot"})
                return true
            }
            if(name==="profileCreate") {
                if(!form.canSubmit || form.draft!=="Sala" || page.navigator.current?.text!=="Sala")return false
                form.apply("create")
                return true
            }
            if(name==="profileSelect") {
                if(!form.hasProfiles || !form.chosen || Controllers.named(form.chosen)!=="Sala")return false
                form.apply("select")
                return true
            }
            if(name==="profileUsed")return form.tab===0 && !!form.chosen && Controllers.pad?.override===form.chosen
            if(name==="profileRule") {
                form.tab=1
                form.context="game"
                form.target="manual:0"
                return form.loaded && !form.assigned
            }
            if(name==="profileApply") {
                if(!form.loaded || form.assigned)return false
                form.apply("associate")
                return true
            }
            if(name==="profileSet")return form.loaded && form.assigned===form.chosen && !Controllers.pad?.override
            if(name==="profileCopy") {
                form.tab=2
                form.operation="duplicate"
                form.draft="Viagem"
                form.apply("duplicate")
                return true
            }
            if(name==="profileManage") {
                if(Controllers.profiles.length!==2 || Controllers.named(form.chosen)!=="Viagem")return false
                form.tab=2
                form.operation="rename"
                const field=page.navigator.targets().find(x=>x instanceof TextInput)
                return form.draft==="Viagem" && field?.text===form.draft
            }
            if(name==="profileDelete") {
                form.removeProfile()
                return form.confirmDelete && Controllers.profiles.length===2
            }
            if(name==="profileDeleted") {
                if(form.confirmDelete)form.removeProfile()
                return Controllers.profiles.length===1 && Controllers.named(form.chosen)==="Sala"
            }
            if(name==="profileClear") {
                form.tab=1
                if(!form.loaded || form.assigned!==form.chosen)return false
                form.apply("associate","")
                return true
            }
            if(name==="profileCleared") return form.loaded && !form.assigned
        }
        if(name==="liveAxes" || name==="liveMapping") {
            const page=gaming.padPanel
            if(!page || Controllers.remote!=="test" || !Controllers.pressed[0] || !(Controllers.axes[0]>.3))return false
            if(page.section==="overview")page.select(Controllers.deviceId)
            page.open(name==="liveAxes" ? "test":"buttons")
            return true
        }
        if(name.startsWith("stick")) {
            const panel=gaming.padPanel
            const nav=panel?.navigator
            if(name==="stickLobby") {
                Controllers.open("controllers")
                return panel?.overview && Controllers.remote==="test" && Controllers.panelAxes && !!nav?.current
            }
            if(name==="stickExit")return !panel && !Controllers.page && !Controllers.panelAxes
            if(name==="stickGuide")return !!gaming.overlay && !Controllers.panelAxes
            if(name==="stickBack" || name==="stickBackHeld")return panel?.section==="device" && !!nav?.current
            if(name==="stickRoot")return panel?.overview && !!nav?.current
            if(!panel || !nav?.current)return false
            const index=nav.targets().indexOf(nav.current)
            if(name==="stickDevice")return panel.section==="device" && index===0 && nav.current.label==="Set up controller"
            if(name==="stickDown")return panel.section==="device" && index===1 && nav.current.label==="General" && Controllers.axisHeld===-1
            if(name==="stickUp")return panel.section==="device" && index===0 && nav.current.label==="Set up controller" && Controllers.axisHeld===-1
            if(name==="stickGeneral")return panel.section==="general"
            if(name==="stickJump")return panel.section==="device" && index>=5
            if(name==="stickScroll")return panel.section==="device" && panel.scrollY>0
            if(name==="stickSetup")return panel.section==="setup" && panel.assistant.step===0
            if(name==="stickNext")return panel.section==="setup" && panel.assistant.step===1
            if(name==="stickListen") {
                panel.open("test")
                if(panel.tester.step===-1)panel.tester.next()
                return !Controllers.panelAxes && index===0
            }
            if(name==="stickSample")return panel.section==="test" && panel.tester.step===0 && index===0 && !Controllers.panelAxes
        }
        if(name==="padLobby" || name==="deviceLobby") {
            Controllers.open("controllers")
            return gaming.padPanel?.overview && (name==="padLobby" ? !Controllers.devices.length : !!Controllers.pad)
        }
        if(name.startsWith("pick")) {
            const page=gaming.padPanel
            if(!page)return false
            if(name==="pickSave") {
                if(page.section!=="advanced")page.open("advanced")
                if(!page.fileAction)page.fileAction="report"
                return !!page.filePicker?.saving && page.filePicker.filename==="Quickintosh.json"
            }
            const picker=page.filePicker
            if(name==="pickKeys") {
                if(!picker?.typing)page.padAction(3)
                return !!picker?.typing
            }
            if(name==="pickWrite") {
                if(picker?.typing)page.padAction(1)
                if(picker)page.padAction(6)
                return !page.fileAction
            }
            if(name==="pickReplace") {
                if(!picker) {page.fileAction="report";return false}
                if(!picker.replaceExisting)page.padAction(6)
                return picker.replaceExisting
            }
            if(name==="pickBack") {
                if(picker)page.padAction(1)
                return !page.fileAction && page.section==="advanced"
            }
        }
        if(name==="padHelp") {
            gaming.padPanel?.open("pair")
            return gaming.padPanel?.section==="pair"
        }
        if(name==="padStatus" || name==="padProbe" || name==="padDenied") {
            const page=gaming.padPanel
            if(!page)return false
            if(name==="padDenied")Controllers.status=Object.assign({},Controllers.status,{permissions:2})
            if(page.section!=="advanced")page.open("advanced")
            const view=page.diagnostics
            if(view.section!=="Services")view.section="Services"
            if(name==="padProbe") {
                if(!view.plumbing) view.probe()
                return view.plumbing==="Unavailable"
            }
            return view.available && (name!=="padDenied" || view.trouble==="Controller access denied")
        }
        if(name==="padHelpBack") {
            if(!gaming.padPanel?.overview) {gaming.padPanel?.back();return false}
            Controllers.open("")
            return true
        }
        if(name==="identifyStart" || name==="listenStart") {
            const panel=gaming.padPanel
            if(!panel || panel.overview)return false
            if(panel.section!=="buttons")panel.open("buttons")
            if(name==="identifyStart") {panel.button=0;panel.capture=true}
            else {panel.editor.mappingIndex=0;panel.editor.listen()}
            return Controllers.listeningForInput
        }
        if(["identifyShort","identifyHold","identifyDpad","listenHold"].includes(name)) {
            const panel=gaming.padPanel
            return panel?.section==="buttons" && !Controllers.listeningForInput &&
                !Controllers.recovered && (name==="listenHold" ? panel.editor.pending.a==="b1":
                    panel.button===(name==="identifyDpad"?12:1))
        }
        if(name==="pairHelp") {
            if(!gaming.padPanel)return false
            gaming.padPanel.open("pair")
            return !!Controllers.status.joycons && !gaming.padPanel.overview
        }
        if(name==="longNames") {
            if(!gaming.padPanel || Controllers.devices.length<1 || Controllers.status.context!=="desktop")return false
            Controllers.backendDevices=Controllers.backendDevices.map(p=>Object.assign({},p,{
                name:"Quickintosh • Controle sem fio para a sala de estar e para viagens "+p.player+" — Wireless Pro Super Extended",
                connection:"Bluetooth",battery:-1
            }))
            return true
        }
        if(name==="longAccess") {
            const page=gaming.padPanel
            if(!page)return false
            if(page.section==="overview")page.select(Controllers.deviceId)
            page.open("access")
            return page.summary.length>70
        }
        if(name.startsWith("chord")) {
            const page=gaming.padPanel
            if(!page || !Controllers.pad || Controllers.remote!=="test" || Controllers.busy)return false
            if(page.section==="overview")page.select(Controllers.deviceId)
            if(page.section!=="buttons")page.open("buttons")
            const editor=page.editor
            if(name==="chordAdd") {
                editor.gesture="chord"
                editor.pendingPartner=10
                editor.write(2)
                return true
            }
            if(name==="chordSave") {
                if(!Controllers.preview || editor.rule.with!==10)return false
                page.padAction(0)
                return true
            }
            if(Controllers.preview && name==="chordVerify") {
                if(editor.rule.with!==10 || editor.rule.hold!==3)return false
                page.padAction(1)
                return true
            }
            if(Controllers.preview || editor.rule.with!==10 || editor.rule.hold!==undefined)return false
            if(name==="chordCancel")return editor.rule.chord===2
            editor.gesture="hold"
            editor.write(3)
            return true
        }
        if(name==="keepButton") {
            const page=gaming.padPanel
            if(!page || Controllers.devices.length<2)return false
            const pad=Controllers.devices[1]
            const button=page.navigator.targets().find(target=>target.controllerId===pad.id)
            if(!button || !page.navigator.select(button))return false
            focusedButton=button
            focusedId=pad.id
            Controllers.backendDevices=Controllers.backendDevices.map(p=>Object.assign({},p,{battery:30+p.player}))
            return true
        }
        if(name==="keepCharge" || name==="keepHotplug" || name==="keepOrder") {
            const page=gaming.padPanel
            if(!page || !focusedButton || !page.navigator.targets().includes(focusedButton) ||
               page.navigator.current!==focusedButton || focusedButton.controllerId!==focusedId)return false
            if(name==="keepOrder") {
                Controllers.backendDevices=Controllers.backendDevices.map(p=>Object.assign({},p,{player:3-p.player}))
                return Controllers.playerRows.get(0).padId===focusedId && page.navigator.current===focusedButton
            }
            return Controllers.devices.length===(name==="keepHotplug" ? 3:2)
        }
        if(name==="dropFocused") {
            if(Controllers.devices.length!==1)return false
            return !focusedButton && !!gaming.padPanel?.navigator.current
        }
        if(name==="calibrateButtons") {
            const page=gaming.padPanel
            return page?.section==="test" && page.tester.step===0 && page.tester.tested["0"] &&
                page.tester.tested["3"] && page.tester.tested["1"] && page.tester.tested["12"]
        }
        if(name.startsWith("calibrate") && gaming.padPanel?.tester){
            const page=gaming.padPanel,t=page.tester
            if(name==="calibrateIdle"){
                if(t.step===0)page.padAction(6)
                if(axisAction!==name){axisAction=name;Controllers.axes=[.47,0,0,0,0,0]}
                return t.step===1 && !t.canAdvance && !t.travel.samples
            }
            if(name==="calibrateCenter"){
                if(axisAction!==name){axisAction=name;Controllers.axes=[.01,0,0,0,0,0]}
                return t.step===1 && t.canAdvance && t.travel.stable
            }
            if(name==="calibrateRange"){
                if(t.step===1)page.padAction(6)
                if(axisAction!==name){axisAction=name;Controllers.axes=[.86,1,0,0,0,0]}
                return t.step===2 && !t.canAdvance && t.travel.covered.length===0
            }
            if(name==="calibrateInspect"){
                if(t.step===2){
                    Controllers.axes=[-.91,-.79,0,0,.9,0]
                    if(t.canAdvance)page.padAction(6)
                }
                const measured=t.travel.result(t.calibration)
                return t.step===3 && measured && t.travel.measured.join(",")==="0,1,4" &&
                    Math.abs(measured.reach[0]-.92)<.0001 && measured.reach[5]===t.calibration.reach[5]
            }
            if(name==="calibrateStop"){
                if(t.step>=0)t.cancel()
                return t.step===-1 && !t.travel.measured.length && !Controllers.preview
            }
        }
        if(name==="padInspect") {
            if(!gaming.padPanel || !Controllers.pad)return false
            if(gaming.padPanel.section==="overview")gaming.padPanel.select(Controllers.deviceId)
            return gaming.padPanel.section==="device"
        }
        if(name==="padRecord" || name==="padEvents" || name==="padStop") {
            const page=gaming.padPanel
            if(!page)return false
            if(page.section!=="advanced")page.open("advanced")
            if(name==="padStop") {
                page.diagnostics.section="Services"
                return !Controllers.logging && Controllers.history.every(e=>e.button===undefined)
            }
            page.diagnostics.section="Recent events"
            if(name==="padRecord") {
                if(!Controllers.logging)Controllers.send({type:"diagnostics",logging:true})
                return Controllers.logging && Controllers.history.length>0
            }
            page.diagnostics.refresh()
            return Controllers.history.some(e=>e.button===2)
        }
        if(name==="idleF1") {
            const library=gaming.browser
            if(!library || library.playing || !keyClick(Qt.Key_F1,library))return false
            return Controllers.page==="library" && !gaming.overlay
        }
        if(name==="libraryOverlay") {
            if(gaming.browser && !gaming.browser.busy){
                retainedLibrary=gaming.browser
                input(5)
                if(Controllers.page!=="library" || gaming.overlay)throw Error("Idle library opened game panel")
                Controllers.open("overlay")
                if(Controllers.page!=="library")throw Error("Idle shortcut opened game panel")
                // Exercise panel widgets independently of the in-game entry gate.
                shell.panelFixture=true
                Controllers.open("overlay")
            }
            return Controllers.page==="overlay" && !!gaming.overlay && gaming.overlayFromLibrary
        }
        if(name==="nestedPanel") {
            if(gaming.overlay) {retainedOverlay=gaming.overlay;gaming.overlay.controllers();return false}
            return gaming.padPanel?.section==="device" && Controllers.pageTrail.join("/")==="library/overlay" &&
                Controllers.status.context==="gaming" && Controllers.remote==="test"
        }
        if(name==="nestedReturn") {
            if(gaming.padPanel){gaming.back();return false}
            return !!gaming.overlay && gaming.overlay===retainedOverlay && gaming.overlayFromLibrary
        }
        if(name==="padGuide") {
            if(gaming.padPanel){retainedPanel=gaming.padPanel;gaming.padPanel.padAction(5);return false}
            return !!gaming.overlay && Controllers.pageTrail.join("/")==="library/controllers"
        }
        if(name==="padReturn") {
            if(gaming.overlay){input(5);return false}
            return !!gaming.padPanel && gaming.padPanel===retainedPanel && gaming.padPanel.section==="overview"
        }
        if(name.startsWith("group")){
            const lib=gaming.browser
            if(!lib || lib.busy || lib.failed)return false
            const t=lib.tools, page=t?.page, selected=t?.sheet.selected?.id
            function pick(id) {
                if(!t || !t.entries.some(e=>e.id===id))return false
                input(selected===id?0:12)
                return false
            }
            if(name==="groupOptions"){
                if(page==="organize"){hideTarget=lib.release?.uid || "";return pick("selected")}
                return page==="selected" && !!hideTarget && t.entries.some(e=>e.id==="visibility" && !e.disabled)
            }
            if(name==="groupHide"){
                if(t)return pick("visibility")
                return lib.games.some(g=>g.uid===hideTarget && g.hidden) && !lib.filtered.some(g=>g.uid===hideTarget)
            }
            if(name==="groupHiddenOnly"){
                if(!t && lib.filter!==3){input(6);return false}
                if(t)return pick("hidden")
                return lib.filter===3 && lib.game?.uid===hideTarget && lib.game.hidden && lib.filtered.length===1
            }
            if(name==="groupRestore"){
                if(!t && lib.filter===3){input(6);return false}
                if(t)return pick("visibility")
                return lib.filter!==3 && lib.game?.uid===hideTarget && !lib.game.hidden
            }
            if(name==="groupListCheck"){
                if(lastClipStep!==name){lib.run("list");lastClipStep=name;return false}
                return !lib.games.some(g=>g.hidden) && lib.game?.uid===hideTarget
            }
            if(name==="groupMenu")return page==="collections"?selected==="create":pick("collections")
            if(name==="groupName")return t?.entry?!!t.entry.field:pick("create")
            if(name==="groupCreated"){
                if(t?.entry){if(!t.entry.field.text)input(0);else input(6);return false}
                return lib.collections.length===1 && lib.collections[0].members.length===1 &&
                       lib.collections[0].members[0]===lib.game.uid
            }
            if(name==="groupOne")return page==="collection"?selected==="show":pick("group:0")
            if(name==="groupGames")return page==="members"?!!t.sheet.selected?.toggle:pick("games")
            if(name==="groupAdd")return lib.collections[0]?.members.length===2?!!t.sheet.selected.toggle:pick("member:1")
            if(name==="groupRemove")return lib.collections[0]?.members.length===1?!t.sheet.selected.toggle:pick("member:1")
            if(name==="groupDetails"){
                if(page==="members"){input(1);return false}
                return page==="collection" && selected==="games"
            }
            if(name==="groupRename")return t?.entry?t.entry.field.text===lib.collections[0].name:pick("rename")
            if(name==="groupChanged"){
                if(t?.entry){if(t.entry.field.text===lib.collections[0].name)input(0);else input(6);return false}
                return page==="collections" && lib.collections[0]?.name.length>1
            }
            if(name==="groupList")return page==="collection"?selected==="show":pick("group:0")
            if(name==="groupView"){
                if(t)return pick("show")
                return lib.filtered.length===1 && lib.collectionName===lib.collections[0].name
            }
            if(name==="groupHidden"){
                if(!t){input(2);return false}
                return page==="filter" && t.entries.some(e=>e.id==="group" && e.value===lib.collectionName)
            }
            if(name==="groupBack"){
                if(lib.collectionName){input(2);return false}
                return lib.filtered.length>1
            }
            if(name==="groupReset"){
                if(t){input(1);return false}
                return lib.tool===-1 && !lib.collectionName
            }
            if(name==="groupManage"){
                if(!t){input(6);return false}
                if(page==="organize")return pick("collections")
                if(page==="collections")return pick("group:0")
                return page==="collection"
            }
            if(name==="groupConfirm")return page==="delete"?selected==="cancel":pick("delete")
            if(name==="groupCancel"){
                if(page==="delete"){input(0);return false}
                return page==="collection" && lib.collections.length===1
            }
            if(name==="groupDelete"){
                if(page==="collection")return pick("delete")
                if(page==="delete")return pick("remove")
                return page==="collections" && !lib.collections.length && lib.filtered.length>1
            }
            if(name==="groupEnd"){
                if(t || !lib.home){input(1);return false}
                return lib.home && !!lib.game
            }
            return false
        }
        if(name.startsWith("keyNav")) {
            if(name==="keyNavConfirm" && keyStep==="Confirm")return !gaming.confirmingExit
            const b=gaming.browser
            if(!b || b.busy || gaming.startingConsole)return false
            const keys={Move:Qt.Key_Right,Shelf:Qt.Key_Down,Library:Qt.Key_E,Menu:Qt.Key_Tab,
                Back:Qt.Key_Escape,Search:Qt.Key_S,Text:Qt.Key_A,Erase:Qt.Key_Backspace,
                Reenter:Qt.Key_A,Submit:Qt.Key_Return,Clear:Qt.Key_Escape,Store:Qt.Key_E,Media:Qt.Key_E,Social:Qt.Key_E,
                Settings:Qt.Key_E,Exit:Qt.Key_Up,Stay:Qt.Key_Return,Leave:Qt.Key_Down,Confirm:Qt.Key_Return}
            const step=name.slice(6)
            if(!keys[step])return false
            // Send one Qt key per step. Never retry a key on a delayed page.
            if(keyStep!==step) {
                const active=gaming.confirmingExit?gaming.presentationExit:gaming.socialView || gaming.shop || b
                if(!active?.activeFocus || !active.visible || !active.enabled)return false
                if(step==="Move") {
                    if(!b.settled || b.featured.length<2 || !b.game)return false
                    keyStart=b.game.uid
                }
                if(!keyClick(keys[step],active))return false
                keyStep=step
                return false
            }
            const menu=b.preferences?.menu
            if(Controllers.method!=="keyboard" && step!=="Confirm")return false
            switch(step) {
            case "Move":return b.home && !!b.game && b.game.uid!==keyStart
            case "Shelf":return b.shelf===1 && b.game?.favorite===true
            case "Library":return b.tab===1 && b.activeFocus && b.game && !b.seeking
            case "Menu":return b.tools?.page==="organize" && b.tools?.sheet.activeFocus
            case "Back":return !b.tools && b.tab===1 && b.activeFocus
            case "Search":return b.keyboard && b.virtualKeys?.field.activeFocus
            case "Text":case "Reenter":return b.search.toLowerCase()==="a" && b.keyboard
            case "Erase":return !b.search && b.keyboard
            case "Submit":return !b.keyboard && b.seeking && b.query.toLowerCase()==="a" && b.activeFocus
            case "Clear":return !b.seeking && !b.query && b.tab===1
            case "Store":return gaming.shop?.mode==="store" && !gaming.shop.busy && gaming.shop.activeFocus
            case "Media":return !gaming.shop && b.mediaHome && b.activeFocus
            case "Social":return gaming.socialView?.mode==="home" && !gaming.community.modifying && gaming.socialView.activeFocus
            case "Settings":return !gaming.socialView && menu?.activeFocus && menu.selected?.id==="pad"
            case "Exit":return menu?.selected?.id==="exit"
            case "Stay":return gaming.confirmingExit && gaming.presentationExit?.selected?.id==="stay"
            case "Leave":return gaming.confirmingExit && gaming.presentationExit?.selected?.id!=="stay"
            case "Confirm":return !gaming.confirmingExit
            }
            return false
        }
        if(name.startsWith("nav")) {
            const lib=gaming.browser
            if(!lib || lib.busy)return false
            const bar=lib.topbar
            if(name==="navHub"){
                if(!lib.inHub){input(12);return false}
                return lib.widgetIndex===0
            }
            if(name==="navHubMusic"){
                if(lib.widgetIndex===0){input(14);return false}
                if(lib.widgetIndex!==3)return false
                return lib.inHub
            }
            if(name==="navHubEdit"){
                if(!lib.customizingHub){input(2);return false}
                if(lib.hubLayout[0]==="0"){input(14);return false}
                return lib.hubLayout==="10000000"
            }
            if(name==="navHubTheme"){
                if(lib.hubField===0){input(12);return false}
                if(lib.hubLayout[1]==="0"){input(14);return false}
                return lib.hubLayout==="11000000"
            }
            if(name==="navHubSave"){
                if(lib.customizingHub){input(0);return false}
                return lib.hubLayout==="11000000"
            }
            if(name==="navHubDiscard"){
                if(!lib.customizingHub && lib.widgetIndex===3){input(14);return false}
                if(!lib.customizingHub && lib.widgetIndex===0){input(2);return false}
                if(lib.customizingHub && lib.hubField<6){input(12);return false}
                if(lib.customizingHub && lib.hubLayout[6]==="0"){input(14);return false}
                if(lib.customizingHub){input(1);return !lib.customizingHub && lib.hubLayout==="11000000"}
                return false
            }
            if(name==="navHubReset"){
                if(!lib.customizingHub && lib.hubLayout!=="00000000"){input(2);return false}
                if(lib.customizingHub){input(lib.hubLayout==="00000000"?0:2);return false}
                return lib.hubLayout==="00000000"
            }
            if(name==="navHubPick"){
                if(!lib.customizingHub){input(2);return false}
                if(lib.hubField!==1){input(12);return false}
                if(!lib.hubBrowser){input(3);return false}
                if(!lib.hubBrowser.count)return false
                if(lib.hubBrowser.selectedFile!=="Central #01.jpg"){input(12);return false}
                return true
            }
            if(name==="navHubPhoto"){
                if(lib.hubBrowser){input(0);return false}
                return lib.hubLayout==="04000000"
            }
            if(name==="navHubWidgets"){
                if(lib.hubField<4){input(12);return false}
                if(lib.hubField===4 && lib.hubLayout[4]!=="3"){input(13);return false}
                if(lib.hubField===5 && lib.hubLayout[5]!=="2"){input(13);return false}
                if(lib.hubField<7){input(12);return false}
                if(lib.hubLayout[7]!=="2"){input(13);return false}
                return lib.hubLayout==="04003202"
            }
            if(name==="navHubCustom"){
                if(lib.customizingHub){input(0);return false}
                return lib.hubLayout==="04003202" && lib.prefs.gamingHubPhoto.endsWith("Central%20%2301.jpg")
            }
            if(name==="navHubMovie"){
                if(!lib.customizingHub){input(2);return false}
                if(lib.hubField!==1){input(12);return false}
                if(lib.hubMoving)return true
                if(lib.hubBrowser){
                    if(lib.hubBrowser.selectedFile==="Loop.mp4")input(0)
                }else if(!lib.hubVideoSelected)input(6)
                return false
            }
            if(name==="navHubStop"){
                if(lib.customizingHub){input(1);return false}
                return !lib.hubMoving && !lib.hubVideoSelected
            }
            if(name==="navHubBack"){
                if(lib.inHub){input(1);return false}
                return lib.home && lib.shelf===0
            }
            if(name==="navHome")return lib.home && bar.current===0 && bar.tabs.length===5 && !!lib.game &&
                bar.width>0 && bar.x>=0 && bar.width+bar.x<=lib.width && lib.prompts.split>0
            if(["navStoreUp","navStoreDown","navMediaUp","navMediaDown","navSocialUp","navSocialDown"].includes(name)){
                const target=name.startsWith("navStore") ? gaming.shop :
                    name.startsWith("navMedia") ? lib.mediaLanding : gaming.socialView?.directory
                if(!target)return false
                const up=name.endsWith("Up")
                if(target.inHeader===up)return true
                input(up?11:12)
                return false
            }
            if(["navProfileLeft","navAddRight","navDirectoryBack"].includes(name)){
                const board=gaming.socialView?.directory
                if(!board)return false
                const target=name==="navProfileLeft"?0:name==="navAddRight"?1:-1
                if(board.featuredIndex!==target)input(target===0?13:target===1?14:1)
                return board.featuredIndex===target && gaming.socialView?.mode==="home"
            }
            if(name.startsWith("navProduct")){
                const shop=gaming.shop
                if(!shop || shop.busy)return false
                const page=shop.productView
                if(name==="navProduct"){
                    if(!page){input(0);return false}
                    if(Controllers.gameWindowReady)return false
                    Controllers.open("overlay")
                    return Controllers.page==="library" && !gaming.overlay && page.visible && !!page.game && page.level===0
                }
                if(name==="navProductBack"){
                    if(page){input(1);return false}
                    return shop.mode==="store"
                }
                if(!page)return false
                if(name==="navProductRead" || name==="navProductClose"){
                    const open=name==="navProductRead"
                    if(page.expanded!==open){input(open?0:1);return false}
                    return true
                }
                const tab=({navProductAbout:1,navProductReviews:2,navProductAwards:3,navProductDlc:4,navProductFriends:5,navProductRelated:6})[name]
                if(page.tab!==tab){input(10);return false}
                return page.level===1
            }
            if(name==="navPlay"){if(lib.heroCursor<0)input(11);return lib.heroCursor===0}
            if(name==="navMore"){if(lib.heroCursor===0)input(14);return lib.heroCursor===1}
            if(name==="navTop"){if(!bar.cursor)input(11);return bar.cursor?.index===0}
            if(name==="navSearchIcon"){
                if(bar.cursor?.symbol!=="search")input(14)
                return bar.cursor?.symbol==="search"
            }
            if(name==="navTopBack"){
                if(bar.cursor)input(1)
                return lib.home && !lib.upperFocus
            }
            if(name==="navTopLibrary"){
                if(lib.tab===1)return !lib.upperFocus
                if(!bar.cursor)input(11)
                else if(bar.cursor.index===0)input(14)
                else if(bar.cursor.index===1)input(0)
                return false
            }
            if(name==="navTopFilter"){if(!lib.filterFocus)input(11);return lib.filterFocus}
            if(name==="navTopGrid"){
                if(lib.upperFocus)input(12)
                return !lib.upperFocus && lib.tab===1
            }
            if(name==="navTopReturn"){
                if(!lib.home)input(1)
                return lib.home && !lib.upperFocus
            }
            if(name==="navKeysBound"){
                if(!lib.keyboard){input(119);return false}
                if(lib.tab!==1 || !lib.seeking || !Controllers.typing)return false
                input(119)
                return true
            }
            if(name==="navKeysClosed")return lib.tab===1 && !lib.keyboard && !lib.seeking && !Controllers.typing
            if(name==="navWelcome" || name==="navReturnFirst") {
                if(lib.editing){input(1);return false}
                return lib.home && !lib.game && lib.emptyActions?.first && lib.emptyActions.selected?.id==="add"
            }
            if(name==="navAddFirst"){
                if(!lib.editing){input(0);return false}
                return lib.editor.page==="newGame" && !lib.editor.hasChanges
            }
            if(name==="navLoadError")return !lib.configurationAvailable && lib.emptyActions?.unavailable &&
                lib.emptyActions.selected?.id==="refresh"
            if(name==="navRetryList"){input(0);return lib.busy}
            if(name==="navDiagnostics"){
                if(!lib.settingsOpen){input(lib.emptyActions?.selected?.id==="settings"?0:12);return false}
                return lib.preferences?.section==="libraryStatus" && lib.preferences.menu.selected?.id==="refresh" &&
                    lib.preferences.menu.rows[0].value===I18n.tr("Unavailable") && lib.historyAvailable
            }
            if(name==="navReturnError"){
                if(lib.settingsOpen){input(1);return false}
                return lib.emptyActions?.unavailable && !lib.configurationAvailable
            }
            if(name==="navExplore"){
                if(lib.tab===2){input(0);return false}
                return lib.tab===1 && !lib.emptyActions && !!lib.game
            }
            if(name==="navHomeBound"){
                if(!lib.home){input(114);return false}
                return !lib.keyboard && !lib.seeking && !Controllers.typing
            }
            if(name==="navFavorites") {
                if(lib.shelf===0){input(12);return false}
                return lib.shelf===1 && !!lib.game?.favorite
            }
            if(name==="navRecent") {
                if(lib.shelf===1){input(11);return false}
                return lib.home && lib.shelf===0
            }
            if(name==="navLibrary" || name==="navBackLibrary") {
                if(gaming.shop || lib.home){input(name==="navLibrary"?10:9);return false}
                return lib.tab===1 && bar.current===1
            }
            if(name==="navOrganizer"){
                if(lib.tool<0){input(4);return false}
                return !!lib.tools && lib.tools.entries[lib.tool]?.id==="add" && lib.tools.sheet.visible
            }
            if(name==="navView"){
                if(lib.tools?.page==="organize"){
                    if(lib.tools.sheet.selected?.id==="view")input(0)
                    else input(12)
                    return false
                }
                return lib.tools?.page==="view" && lib.tools.sheet.selected?.id==="layout" && lib.posters
            }
            if(name==="navPosters"){
                if(lib.tools?.page==="view"){
                    if(!shell.choice && lib.posters){shell.choice=1;input(0);return false}
                    if(shell.choice===1 && !lib.posters){shell.choice=2;input(0);return false}
                    if(shell.choice!==2 || !lib.posters)return false
                    input(1);return false
                }
                if(lib.tools){input(1);return false}
                return lib.posters && lib.tool===-1
            }
            if(name==="navFilter"){
                if(lib.tool<0){input(2);return false}
                return lib.tools?.page==="filter" && lib.tools.sheet.selected?.id==="installed"
            }
            if(name==="navStarred" || name==="navAll" || name==="navEmptyFavorites") {
                const favorites=name!=="navAll"
                if(lib.tab===(favorites?2:1)){
                    if(lib.tools){input(3);return false}
                    if(name==="navEmptyFavorites")return !lib.game && lib.emptyActions?.favorites && lib.emptyActions.selected?.id==="clear"
                    return bar.current===1 && lib.tool<0 &&
                        (!favorites || (lib.filtered.length>0 && lib.filtered.every(g=>g.favorite)))
                }
                if(lib.tool<0){input(2);return false}
                if(!lib.tools)return false
                if(lib.tools.entries[lib.tool]?.id!=="favorites"){input(12);return false}
                input(0);return false
            }
            if(name==="navNoGames") {
                if(lib.filter===3){
                    if(lib.tools){input(3);return false}
                    return !lib.filtered.length && !lib.game && lib.emptyActions?.selected?.id==="filters"
                }
                if(lib.tool<0){input(2);return false}
                if(lib.tools?.sheet.selected?.id!=="hidden"){input(11);return false}
                input(0);return false
            }
            if(name==="navReset") {
                if(!lib.tools && lib.filter===3){input(2);return false}
                if(lib.tools){input(lib.filter?2:3);return false}
                return lib.filter===0 && lib.filtered.length>0 && !!lib.game
            }
            if(name==="navStarredNext"){
                const grid=lib.coverGrid
                if(grid.count>1 && grid.currentIndex===0){input(14);return false}
                return lib.favoriteShelf && grid.flow===GridView.FlowTopToBottom &&
                    grid.currentItem?.width>50 && grid.currentItem.height>50 && grid.currentItem.x>=grid.contentX
            }
            if(name==="navLocalResults"){
                if(!lib.query){
                    if(lib.coverGrid.count>1 && lib.coverGrid.currentIndex!==1){lib.coverGrid.currentIndex=1;return false}
                    lib.finishSearch("  a  ")
                    return false
                }
                const grid=lib.coverGrid
                if(grid.count>1 && grid.currentIndex===0){input(12);return false}
                return lib.query==="a" && lib.localResults && grid.columns===1 && grid.currentItem?.chosen &&
                    grid.width<lib.width*.6 && lib.game===lib.filtered[grid.currentIndex]
            }
            if(name==="navLocalBack"){
                if(lib.seeking){input(1);return false}
                return lib.browsingLibrary && !lib.query && lib.coverGrid.width>lib.width*.6 &&
                    lib.coverGrid.currentIndex===Math.min(1,lib.coverGrid.count-1)
            }
            if(name==="navFind"){
                if(!lib.keyboard){input(3);return false}
                if(!lib.virtualKeys)return false
                const field=lib.virtualKeys.field
                if(!field.text){field.text=lib.candidates[0].name.slice(0,2);return false}
                return lib.search===field.text && !lib.query
            }
            if(name==="navNone" || name==="navNoResults"){
                if(lib.keyboard){
                    lib.virtualKeys.field.text="zz_no_matching_entry"
                    input(6);return false
                }
                return !!lib.emptyActions && lib.emptyActions.selected?.id==="search" && !lib.game &&
                    lib.query==="zz_no_matching_entry" && !lib.editing
            }
            if(name==="navRevise"){
                if(!lib.keyboard){input(0);return false}
                return !!lib.virtualKeys && lib.search===lib.query
            }
            if(name==="navCancelEdit"){
                if(lib.keyboard){input(2);input(1);return false}
                return lib.emptyActions && lib.query==="zz_no_matching_entry" && !lib.editing
            }
            if(name==="navClear"){
                if(lib.emptyActions){input(lib.emptyActions.selected.id==="clear"?0:14);return false}
                return lib.filtered.length>0 && !!lib.game && !lib.seeking && !lib.query && !lib.editing
            }
            if(name==="navShop" || name==="navBackShop"){
                if(!gaming.shop){input(name==="navShop"?10:9);return false}
                return gaming.shop.mode==="store" && !gaming.shop.busy
            }
            if(name==="navMedia" || name==="navBackMedia"){
                if(gaming.shop || gaming.socialView){input(name==="navMedia"?10:9);return false}
                return lib.tab===3 && bar.current===3
            }
            if(name==="navSocial" || name==="navSocialTab"){
                if(!gaming.socialView) {
                    if(name==="navSocial")input(10)
                    else bar.change(4)
                    return false
                }
                return gaming.socialView.mode==="home" && !gaming.community.modifying
            }
            if(name==="navSettings"){
                if(gaming.socialView){input(10);return false}
                return lib.settingsOpen && !!lib.preferences?.menu
            }
            if(name==="navFirst" || name==="navBackHome"){
                if(lib.settingsOpen || !lib.home){input(name==="navFirst"?10:9);return false}
                return bar.current===0
            }
            return false
        }
        if(name==="lastTab" || name==="firstTab") {
            if(gaming.browser?.settingsOpen){input(name==="lastTab"?9:10);return false}
            return !!gaming.browser && gaming.browser===retainedLibrary && gaming.browser.tab===(name==="lastTab"?3:0)
        }
        if(name==="settingsTab") {
            if(!gaming.browser || gaming.startingConsole)return false
            if(!gaming.browser.settingsOpen){retainedLibrary=gaming.browser;input(10);return false}
            return !!gaming.browser.preferences?.menu && Controllers.status.context==="gaming" &&
                Controllers.remote==="navigate" && !gaming.padPanel
        }
        if(/^blue[A-Z]/.test(name)){
            const p=gaming.browser?.preferences, m=p?.menu, sheet=p?.subview
            const key="device:02:00:00:00:10:02"
            if(name==="blueReturn"){
                if(sheet){input(1);return false}
                return p?.section==="connectivity" && m.selected?.id==="bluetooth" && !BluetoothState.viewers
            }
            if(!sheet && name==="blueOpen"){
                if(m?.selected?.id==="wifi")input(12)
                if(m?.selected?.id==="bluetooth")input(0)
                return false
            }
            if(!sheet || sheet.wireless || sheet.busy)return false
            const device=sheet.picked,id=sheet.selected?.id
            function action(target) {
                if(sheet.rows.some(row=>row.id===target && !row.disabled)){
                    for(let i=0;i<sheet.rows.length && sheet.selected?.id!==target;i++)input(12)
                    if(sheet.selected?.id===target)input(0)
                }
                return false
            }
            if(name==="blueOpen")return sheet.present && sheet.radio && sheet.rows.length===3 && id==="toggle"
            if(name==="blueScan")return sheet.discovering ? sheet.rows.some(row=>row.id===key) && BluetoothState.viewers===1:action("scan")
            if(name==="blueDevice")return sheet.mode==="device" ? device?.name==="Studio" && !device.paired:action(key)
            if(name==="blueWarn" || name==="bluePair")return sheet.mode==="confirmDevice"?id==="back" && !device.paired:action("pair")
            if(name==="blueCancel"){
                if(sheet.mode==="confirmDevice"){input(1);return false}
                return !device.paired && id==="pair"
            }
            if(name==="blueConnected")return sheet.mode==="device"?device?.connected && device.paired && id==="power":action("confirm")
            if(name==="blueDisconnect")return sheet.mode==="confirmDevice"?id==="back" && sheet.pendingDisconnect:action("detach")
            if(name==="blueDetached")return sheet.mode==="device"?device?.paired && !device.connected && id==="power":action("confirm")
            if(name==="blueRejoin")return device?.connected?id==="power":action("attach")
            if(name==="blueDetails")return sheet.mode==="device"?device?.connected && sheet.output?.name==="bluez_output.02_00_00_00_10_02.1" &&
                sheet.microphone?.name==="bluez_input.02_00_00_00_10_02.0":action(key)
            if(name==="blueAudio" || name==="blueVoice"){
                const channel=name==="blueAudio"?"output":"input"
                if(sheet.rows.find(row=>row.id===channel)?.toggle)return true
                return action(channel)
            }
            if(name==="blueChoose")return sheet.mode==="output"?sheet.selected?.endpoint===sheet.output:action("output")
            if(name==="blueSwitched"){
                if(sheet.mode==="output"){
                    const sink=sheet.rows.find(row=>row.endpoint?.name==="virtual-speakers")
                    return sink?action(sink.id):false
                }
                return id==="output" && !sheet.selected.toggle && sheet.rows.find(row=>row.id==="input")?.toggle
            }
            if(name==="blueForget" || name==="blueRemove")return sheet.mode==="forgetDevice"?id==="back" && sheet.paired:action("forget")
            if(name==="blueKeep"){
                if(sheet.mode==="forgetDevice"){input(0);return false}
                return id==="forget" && sheet.paired && device?.connected
            }
            if(name==="blueRemoved"){
                if(sheet.mode==="forgetDevice")return action("removeDevice")
                return !sheet.mode && !device && !sheet.rows.some(row=>row.id===key) && BluetoothState.pairedDevices.length===1 &&
                    BluetoothState.pairedDevices[0].name==="DualSense" && BluetoothState.pairedDevices[0].connected
            }
            if(name==="blueList"){
                if(sheet.mode){input(1);return false}
                return id===key && BluetoothState.pairedDevices.length===2
            }
        }
        if(/^radio[A-Z]/.test(name)){
            const p=gaming.browser?.preferences
            if(!p)return false
            const sheet=p.subview, menu=p.menu
            if(name==="radioOpen" && !sheet){input(0);return false}
            if(name==="radioReturn"){
                if(sheet){input(1);return false}
                return p.section==="connectivity" && menu.selected?.id==="wifi" && menu.activeFocus
            }
            if(name==="radioHome"){
                if(p.section){input(1);return false}
                if(menu.selected?.id!=="pad"){input(11);return false}
                return menu.activeFocus
            }
            if(!sheet || !sheet.wireless || sheet.busy)return false
            const id=sheet.selected?.id
            function select(key) {
                const position=sheet.rows.findIndex(row=>row.id===key && !row.disabled)
                if(position<0)return false
                for(let n=0;n<sheet.rows.length && sheet.selected?.id!==key;n++)input(12)
                if(sheet.selected?.id===key)input(0)
                return false
            }
            if(name==="radioOpen")return !sheet.mode && sheet.rows.length===6 && sheet.activeName==="Casa" && id==="toggle"
            if(name==="radioInfo")return sheet.mode==="network"?sheet.aliasName==="Casa" && sheet.active && sheet.profile?.auto &&
                sheet.profile.metered===0 && id==="state":select("network:Casa")
            if(name==="radioAuto")return sheet.profile?.auto===false?id==="auto":select("auto")
            if(name==="radioLimit"){
                if(sheet.profile?.metered===1)return id==="metered" && !sheet.profile.auto
                if(id==="auto")input(12)
                if(sheet.selected?.id==="metered")input(14)
                return false
            }
            if(name==="radioTest")return sheet.mode==="report"?sheet.testResult==="portal":select("check")
            if(name==="radioResume"){
                if(sheet.mode==="report"){input(1);return false}
                return id==="check" && sheet.profile.metered===1 && !sheet.profile.auto
            }
            if(name==="radioForget" || name==="radioRemove"){
                if(!sheet.mode)return select("network:Casa")
                return sheet.mode==="forgetNetwork"?id==="back" && !sheet.active && sheet.activeName==="Sala":select("forgetWifi")
            }
            if(name==="radioPreserve"){
                if(sheet.mode==="forgetNetwork"){input(0);return false}
                return id==="forgetWifi" && sheet.profile?.metered===1 && !sheet.profile.auto
            }
            if(name==="radioRemoved"){
                if(sheet.mode==="forgetNetwork")return select("removeNetwork")
                return !sheet.mode && sheet.activeName==="Sala" && id==="network:Casa" && !sheet.selected.known
            }
            if(name==="radioBack"){
                if(sheet.mode){input(1);return false}
                return id==="network:Casa"
            }
            if(name==="radioJoin")return sheet.mode==="network"?sheet.aliasName==="Sala" && !sheet.choice.known && !sheet.remember:select("network:Sala")
            if(name==="radioConfirm")return sheet.mode==="confirmNetwork"?id==="back":select("connect")
            if(name==="radioPassword" || name==="radioAgain"){
                if(!sheet.entry)return select("join")
                if(!sheet.entry.secret || !Controllers.typing || !sheet.entry.field.activeFocus)return false
                if(!sheet.entry.field.length)for(let i=0;i<8;i++)input(0)
                return sheet.entry.field.text==="AAAAAAAA" && !sheet.entry.field.displayText.includes("A")
            }
            if(name==="radioCancel"){
                if(sheet.entry){input(1);return false}
                return !sheet.draft && !Controllers.typing && sheet.mode==="confirmNetwork" && sheet.activeName==="Casa"
            }
            if(name==="radioRejected"){
                if(sheet.entry){input(6);return false}
                return sheet.mode==="status" && sheet.result==="failed" && sheet.activeName==="Casa" && !sheet.draft
            }
            if(name==="radioRetry"){
                if(sheet.entry){
                    if(sheet.entry.field.length)return false
                    input(3)
                    for(let i=0;i<8;i++)input(0)
                    return sheet.entry.field.text==="aaaaaaaa" && !sheet.entry.field.displayText.includes("a")
                }
                if(sheet.mode==="status")return select("retry")
                return select(!sheet.mode?"network:Sala":sheet.mode==="network"?"connect":"join")
            }
            if(name==="radioSuccess"){
                if(sheet.entry){input(6);return false}
                return sheet.mode==="status" && sheet.result==="ok" && !sheet.draft
            }
            if(name==="radioVerified"){
                if(sheet.mode){input(1);return false}
                return sheet.activeName==="Sala" && id==="network:Sala"
            }
            if(name==="radioHidden")return sheet.entry?sheet.editing==="hidden" && !sheet.entry.secret:select("hidden")
            if(name==="radioHiddenName"){
                if(sheet.entry){sheet.entry.field.text="Rede privada";input(6);return false}
                return sheet.mode==="network" && sheet.protection==="wpa-psk" && sheet.choice?.hidden
            }
            if(name==="radioHiddenMode"){
                if(id==="connect"){input(12);input(0);input(12);input(14);return false}
                return id==="security" && sheet.protection==="sae" && sheet.remember
            }
            if(name==="radioHiddenCancel"){
                if(sheet.mode){input(1);return false}
                return !sheet.remember && id==="hidden" && sheet.activeName==="Sala"
            }
            if(name==="radioWarn")return sheet.mode==="off"?id==="cancel":select("toggle")
            if(name==="radioKeep"){
                if(sheet.mode){input(0);return false}
                return sheet.radio && id==="toggle" && sheet.activeName==="Sala"
            }
        }
        if(/^pref[A-Z]/.test(name)) {
            const p=gaming.browser?.preferences
            if(name==="prefRepeat" && gaming.padPanel)return gaming.padPanel.section==="access"
            if(name==="prefReturn" && gaming.padPanel){Controllers.rawMove(1);return false}
            if(!p)return false
            const m=p.menu, s=p.section, id=m.selected?.id, sub=p.subview
            function pick(key) {
                const pos=m.rows.findIndex(r=>r.id===key && !r.disabled)
                if(pos<0)return false
                for(let i=0; i<m.rows.length && m.index!==pos; i++)input(12)
                if(m.index===pos)input(0)
                return false
            }
            function section(key,first) {
                if(!s)return pick(key)
                if(s!==key){input(1);return false}
                return id===first && m.visible && !p.typing
            }
            if(name==="prefProfile") {
                if(!gaming.socialView){input(2);return false}
                return gaming.community.page==="me" && !!gaming.community.person?.id
            }
            if(name==="prefProfileBack"){
                if(gaming.socialView){input(1);return false}
                return !s && id==="pad" && m.activeFocus
            }
            if(name==="prefSearch"){
                if(!p.entry){input(3);return false}
                if(!Controllers.typing || !p.entry.field.activeFocus)return false
                const label=I18n.tr("Replay and recording")
                p.entry.field.text=label.substring(0,4)
                return true
            }
            if(name==="prefLetters"){
                if(!p.entry?.board)return false
                const kb=p.entry.board, field=p.entry.field, label=I18n.tr("Replay and recording").substring(0,4)
                field.text=""
                input(0)
                if(field.text!=="A")return false
                input(2);input(3);input(0)
                if(field.text!=="a")return false
                input(12);input(12)
                for(let n=0;n<6 && kb.activeKey!=="◌";n++)input(14)
                if(kb.activeKey!=="◌")return false
                input(0);input(0)
                if(field.text!=="aá")return false
                input(4);input(0)
                if(field.text!=="aá1")return false
                input(4);input(10);input(9)
                field.text=label
                return field.text===label
            }
            if(name==="prefSearchResult" || name==="prefBackResult"){
                if(p.entry){input(6);return false}
                if(s==="events"){input(1);return false}
                return s==="results" && id==="events.recording" && !Controllers.typing && m.activeFocus
            }
            if(name==="prefFocus") {
                if(s==="results"){input(0);return false}
                return s==="events" && id==="recording" && !p.subview
            }
            if(name==="prefHome") {
                if(s){input(1);return false}
                return id==="pad" && m.rows.map(row=>row.id).join(",")===
                    "pad,display,appearance,access,connectivity,library,streaming,events,community,system,exit"
            }
            if(name==="prefStreaming"){
                const cloud=gaming.browser.cloud
                if(!cloud.visible)return pick("streaming")
                return cloud.activeFocus && !cloud.busy && cloud.page==="settings" && cloud.accounts.length===2
            }
            if(name==="prefStreamingBack"){
                if(gaming.browser.cloud.visible){input(1);return false}
                return !s && id==="streaming" && m.activeFocus
            }
            if(name==="prefStreamSearch"){
                if(s==="results")return id==="streaming.set:bitrate"
                if(!p.entry){input(3);return false}
                if(!p.entry?.board || !Controllers.typing)return false
                p.entry.field.text=I18n.tr("Bitrate limit")
                input(6)
                return false
            }
            if(name==="prefStreamFocus"){
                const c=gaming.browser.cloud
                if(!c.visible){input(0);return false}
                return c.activeFocus && !c.busy && c.page==="quality" && c.selected?.id==="set:bitrate"
            }
            if(name==="prefStreamRoot"){
                const c=gaming.browser.cloud
                if(c.page==="quality"){input(1);return false}
                return c.activeFocus && c.page==="settings" && c.selected?.id==="quality"
            }
            if(name==="prefStreamReturn"){
                if(gaming.browser.cloud.visible || s){input(1);return false}
                return id==="streaming" && m.activeFocus
            }
            if(name==="prefDisplay")return section("display","screen")
            if(name==="prefOutputs")return s==="monitors" ? !!sub?.outputs && sub.rows.length===2 && sub.selected?.output==="":pick("screen")
            if(name==="prefLeaveOutputs"){
                if(s==="monitors"){input(1);return false}
                return id==="screen" && m.activeFocus
            }
            if(name==="prefResolution" || name==="prefFrequency"){
                const resolution=name==="prefResolution", target=resolution?"resolution":"frequency"
                if(!sub)return pick(target)
                return s===target && !sub.busy && !sub.problem && sub.rate===120 && sub.size==="1920x1080" &&
                    sub.selected?.active && sub.rows.length===(resolution?4:2) && !sub.confirming
            }
            if(["prefPreviewMode","prefPreviewIdle","prefPreviewRate"].includes(name)){
                if(!sub || sub.busy || sub.problem)return false
                const expected=name==="prefPreviewRate"?"1920x1080@60.00":"2560x1440@120.00"
                if(!sub.confirming){
                    if(sub.selected?.mode!==expected){input(11);return false}
                    input(0)
                    return false
                }
                return sub.candidate===expected && sub.selected?.id==="revert" && sub.seconds>0 && sub.seconds<=15
            }
            if(name==="prefRevert" || name==="prefAutoRevert"){
                if(!sub || sub.busy || sub.problem)return false
                if(sub.confirming && name==="prefRevert"){input(1);return false}
                return s==="resolution" && !sub.confirming && sub.selected?.active && sub.rate===120 && sub.size==="1920x1080"
            }
            if(name==="prefConfirmRate"){
                if(!sub || sub.busy || sub.problem)return false
                if(sub.confirming){
                    if(sub.selected?.id==="revert"){input(14);return false}
                    if(sub.selected?.id==="keep")input(0)
                    return false
                }
                return sub.rate===60 && sub.selected?.active && sub.size==="1920x1080"
            }
            if(name==="prefDisplayHome"){
                if(s){input(1);return false}
                if(id==="display"){input(11);return false}
                return id==="pad" && m.activeFocus
            }
            if(name==="prefModeBack" || name==="prefRateBack"){
                if(sub){input(1);return false}
                return s==="display" && id===(name==="prefRateBack"?"frequency":"resolution") && m.activeFocus
            }
            if(name==="prefBounds"){
                if(s==="display"){input(2);return false}
                if(!sub?.activeFocus || sub.candidate===undefined)return false
                for(let i=0;i<20 && sub.candidate>85;i++)input(13)
                return sub.candidate===85 && p.prefs.gamingSafePercent===100
            }
            if(name==="prefRestartBounds"){
                if(sub.candidate!==100){input(2);return false}
                return p.prefs.gamingSafePercent===100
            }
            if(name==="prefFrame"){
                while(sub.candidate>96 && sub.candidate<=100){
                    const last=sub.candidate
                    input(13)
                    if(last===sub.candidate)return false
                }
                return sub.candidate===96 && p.prefs.gamingSafePercent===100
            }
            if(name==="prefDontSave"){
                if(s==="safe"){input(1);return false}
                return id==="screen" && s==="display" && p.prefs.gamingSafePercent===100
            }
            if(name==="prefSaved"){
                if(s==="safe"){input(13);input(13);input(0);return false}
                if(p.prefs.gamingSafePercent===100)return pick("safe")
                return s==="display" && id==="safe" && p.prefs.gamingSafePercent===98 && Math.abs(gaming.browser.parent.scale-.98)<.001
            }
            if(name==="prefUnscale"){
                if(s==="safe"){input(2);input(0);return false}
                if(p.prefs.gamingSafePercent===98)return pick("safe")
                return s==="display" && id==="safe" && p.prefs.gamingSafePercent===100 && gaming.browser.parent.scale===1
            }
            if(name==="prefStyles")return s==="prompts"?id==="style.auto" && Controllers.promptStyle==="auto":pick("prompts")
            if(name==="prefPlayStation" || name==="prefNintendo" || name==="prefRestoreStyle"){
                const style=name==="prefPlayStation"?"PlayStation":name==="prefNintendo"?"Nintendo":"auto"
                if(Controllers.promptStyle!==style)return pick("style."+style)
                const pad=Controllers.pad
                const glyph=style==="PlayStation"?"×":style==="Nintendo"?"B":Controllers.nameFor(0,pad)
                return !!pad && Controllers.promptName(0,pad)===glyph &&
                    Controllers.promptButton(pad,0)===Controllers.physicalFor(pad,0) && id==="style."+style
            }
            if(name==="prefRegion")return s==="language"?id==="locale.auto":pick("language")
            if(name==="prefTranslate" || name==="prefLanguageBack"){
                const lang=Quickshell.env("QI_TEST_LANG")
                const wanted=name==="prefLanguageBack"?lang:lang==="en"?"es":"en"
                if(I18n.lang!==wanted)return pick("locale."+wanted)
                return I18n.ready && m.title===I18n.tr("Language and region") && id==="locale."+wanted
            }
            if(name==="prefClock" || name==="prefClockRestore"){
                const twelve=name==="prefClock"
                if(p.prefs.gamingClock12!==twelve)return pick("clock")
                const example=GamePresentation.time(new Date(2026,1,15,16,32,0))
                return id==="clock" && (twelve?example.includes("4:32") && !example.includes("16:32"):example==="16:32")
            }
            if(name==="prefTyping")return s==="keyboard"?id==="keyboardLang":pick("keyboard")
            if(name==="prefAlphabet"){
                if(p.prefs.gamingKeyLang!=="es")return pick("keyboardLang")
                return id==="keyboardLang"
            }
            if(name==="prefChangeOrder")return p.prefs.gamingKeyLayout==="AZERTY"?id==="keyLayout":pick("keyLayout")
            if(name==="prefTypeFlag")return p.prefs.gamingAutoShift?id==="autoShift":pick("autoShift")
            if(name==="prefPreviewKeyboard")return p.entry?Controllers.typing && p.entry.field.activeFocus && p.testKeyboard:pick("tryKeys")
            if(name==="prefCheckKeys"){
                const kb=p.entry.board, field=p.entry.field
                if(kb.language!=="es" || kb.layout!=="AZERTY" || !kb.rows[2].toUpperCase().includes("Ñ"))return false
                if(!field.length){input(0);input(0);return false}
                return field.text==="Qq" && kb.lower
            }
            if(name==="prefReturnKeys"){
                if(p.entry){input(6);return false}
                return !p.testKeyboard && !Controllers.typing && m.activeFocus && id==="tryKeys" && p.query===""
            }
            if(name==="prefRepeatDelete" || name==="prefRestoreDelete"){
                const repeat=name==="prefRestoreDelete"
                return p.prefs.controllerDelete===repeat?id==="repeatDelete":pick("repeatDelete")
            }
            if(name==="prefSystemReturn"){
                if(s!=="system"){input(1);return false}
                return id==="language" && m.activeFocus
            }
            if(name==="prefSound"){
                if(!sub)return pick("sound")
                return s==="sound" && !!sub.audio && sub.rows.filter(row=>row.sink).length===2 && sub.selected?.id==="volume"
            }
            if(name==="prefSoundMute"){
                if(sub?.selected?.id==="volume"){input(12);input(0);return false}
                return sub?.selected?.id==="mute" && sub.audio.muted
            }
            if(name==="prefMixer"){
                if(!sub?.apps.length)return false
                if(sub.audio.muted){input(0);return false}
                if(!sub.selected?.app){input(12);return false}
                beforeAudio=sub.apps[0].nodes[0].audio.volume
                return sub.selected.label==="Studio" && !sub.selected.silent && beforeAudio>0
            }
            if(name==="prefMixerMute" || name==="prefMixerRestore"){
                const mute=name==="prefMixerMute"
                if(sub?.selected?.silent!==mute){input(0);return false}
                return sub.apps[0].nodes[0].audio.muted===mute && !sub.audio.muted
            }
            if(name==="prefMixerLevel"){
                const player=sub?.apps[0]?.nodes[0]?.audio
                if(!player)return false
                if(Math.abs(player.volume-beforeAudio)<.001){input(13);return false}
                return player.muted && sub.selected.silent && Math.abs(player.volume-beforeAudio+.05)<.002
            }
            if(name==="prefMixerGone"){
                return !!sub?.audio && !sub.audio.muted && !sub.apps.some(a=>a.name==="Studio") &&
                    !sub.rows.some(row=>row.label==="Studio") && sub.selected?.sink===sub.panel.sink && !sub.selected.stepper &&
                    sub.rows.filter(row=>row.sink).length===2
            }
            if(name==="prefSoundBack"){
                if(sub){if(sub.audio?.muted)input(0);input(1);return false}
                return s==="display" && id==="sound"
            }
            if(name==="prefInput")return sub?s==="microphone":pick("microphone")
            if(name==="prefMicMute"){
                if(!sub?.audio)return false
                if(sub.selected?.id==="volume"){input(12);return false}
                if(!sub.audio.muted){input(0);return false}
                beforeAudio=sub.audio.volume
                return sub.selected?.id==="mute"
            }
            if(name==="prefMicGain"){
                if(sub.selected?.id==="mute"){input(11);return false}
                if(Math.abs(sub.audio.volume-beforeAudio)<.001){input(beforeAudio>=.05?13:14);return false}
                return sub.selected?.id==="volume" && sub.audio.muted
            }
            if(name==="prefDisplayReturn"){
                if(sub){input(1);return false}
                return id==="microphone" && m.activeFocus
            }
            if(name==="prefTone")return gaming.musicHub?!!gaming.musicHub.equalizer:pick("equalizer")
            if(name==="prefToneBack"){
                if(gaming.musicHub){input(1);return false}
                return id==="equalizer" && m.activeFocus
            }
            if(name==="prefVisual")return section("appearance","art")
            if(name==="prefAccess")return section("access","size")
            if(name==="prefRepeat")return pick("hand")
            if(name==="prefReturn")return id==="hand" && m.activeFocus
            if(name==="prefNetwork")return section("connectivity","wifi")
            if(name==="prefTV"){
                if(s==="connectivity")return pick("tv")
                return s==="tv" && !p.tvBusy && id==="tvPower" && !p.tvState.active
            }
            if(name==="prefTVPin"){
                if(!p.tvState.active){p.tvState={active:true,address:"192.168.1.12",clients:1};return false}
                if(id==="tvPower"){input(12);input(14);input(0);input(13);return false}
                return id==="tvCode" && p.tvDigit===1 && p.tvPin==="1900"
            }
            if(name==="prefTVForget")return s==="tvConfirm"?id==="tvCancel":pick("tvForget")
            if(name==="prefWifi" && (s==="tvConfirm" || s==="tv")){input(1);return false}
            if(name==="prefWifi")return sub?s==="wifi" && sub.rows.length>0:pick("wifi")
            if(name==="prefBT"){
                if(s==="wifi"){input(1);return false}
                return sub?s==="bluetooth" && sub.rows.length>0:pick("bluetooth")
            }
            if(name==="prefLibrary")return section("library","accounts")
            if(["prefAccounts","prefStorage","prefDownloads"].includes(name)){
                const key=({prefAccounts:"accounts",prefStorage:"storage",prefDownloads:"preferences"})[name]
                if(!gaming.shop)return pick(key)
                if(gaming.commerce.busy)return false
                if(id!==key){input(1);return false}
                return gaming.shop.mode===(key==="storage"?"disk":key) && !gaming.commerce.error
            }
            if(name==="prefEvents") {
                if(gaming.shop){input(1);return false}
                return section("events","recording")
            }
            if(name==="prefClips")return sub?sub.mode==="settings" && !gaming.capture.enabled && !gaming.capture.live:pick("recording")
            if(name==="prefDuration"){
                if(!sub)return false
                if(sub.mode==="settings"){if(sub.sheet.selected?.id==="duration")input(0);else input(12);return false}
                return sub.mode==="duration" && sub.draft===gaming.capture.duration
            }
            if(name==="prefDurationBack"){
                if(sub?.mode==="duration"){input(1);return false}
                return sub?.mode==="settings" && sub.sheet.selected?.id==="duration"
            }
            if(name==="prefCaptureReturn"){
                if(sub){input(1);return false}
                return id==="recording" && !gaming.capture.enabled && m.activeFocus
            }
            if(name==="prefNotices")return s==="notices"?id==="desktop":pick("notices")
            if(name==="prefChange"){
                if(id==="desktop"){
                    input(12);input(0);input(12);input(12);input(12);input(14);input(12);input(14)
                    return false
                }
                return id==="corner" && p.prefs.gamingNoticePosition===1 && !p.prefs.gamingNoticeContacts &&
                    p.prefs.gamingNoticeDuration===4000 && !gaming.community.allowsKind("message") &&
                    gaming.community.allowsKind("achievement") && gaming.community.allowsKind("download")
            }
            if(name==="prefPeople")return section("community","me")
            if(name==="prefPrivacy")return gaming.socialView?gaming.community.page==="privacy" && !!gaming.socialView.personal:pick("privacy")
            if(name==="prefSystem"){
                if(gaming.socialView){input(1);return false}
                return section("system","guide")
            }
            if(name==="prefHealth")return s==="performance"?id==="cancel":pick("performance")
            if(name==="prefSystemBack") {
                if(s==="performance"){input(1);return false}
                return s==="system" && id==="performance" && m.activeFocus
            }
        }
        if(name==="quickSettings") {
            if(!gaming.browser || gaming.startingConsole)return false
            if(!gaming.browser.settingsOpen) {
                retainedLibrary=gaming.browser
                input(9)
                return false
            }
            return gaming.browser.preferences?.menu.selected?.id==="pad" && !gaming.padPanel
        }
        if(name==="quickSystem") {
            const settings=gaming.browser?.preferences
            if(!settings)return false
            if(!settings.section) {input(11);input(11);input(0);return false}
            return settings.section==="system" && settings.menu.selected?.id==="guide" && !!settings.prefs.gamingGuide
        }
        if(name==="quickExit") {
            const settings=gaming.browser?.preferences
            if(!settings)return false
            if(!gaming.confirmingExit) {
                if(settings.section)input(1)
                if(settings.menu.selected?.id==="system")input(12)
                if(settings.menu.selected?.id==="pad")input(11)
                if(settings.menu.selected?.id!=="exit")return false
                input(0)
                return false
            }
            return gaming.presentationExit?.selected?.id==="stay"
        }
        if(name==="quickStay") {
            if(gaming.confirmingExit){input(0);return false}
            return gaming.browser?.preferences?.menu.selected?.id==="exit" && gaming.immersive
        }
        if(name==="quickDesktop") {
            if(gaming.confirmingExit){input(12);input(0);return false}
            return !Controllers.page && !gaming.immersive && !GameMode.quickGaming && !GameMode.manual &&
                !gaming.browser && !gaming.session.wanted && !Controllers.pageTrail.length
        }
        if(name==="quickReady")return !!gaming.browser?.game && !gaming.startingConsole && gaming.session.prepared &&
            gaming.immersive && GameMode.quickGaming && !GameMode.manual && Controllers.page==="library"
        if(name==="firstLeave"){
            if(gaming.library){gaming.leaveGame("");return false}
            return !gaming.session.wanted && !gaming.community.prepared && !gaming.community.state
        }
        if(name==="returningPlayer")return gaming.community.signingIn && gaming.community.person.name==="Alex" &&
            gaming.socialView?.mode==="profiles" && gaming.socialView?.sheet.selected?.local?.id===gaming.community.person.id
        if(name==="firstPlayer")return gaming.community.signingIn && gaming.community.firstPlayer &&
            gaming.socialView?.sheet.selected?.id==="name"
        if(name==="firstName"){
            if(!gaming.socialView?.editing){input(0);return false}
            return gaming.socialView.editing==="name"
        }
        if(name==="firstAvatar"){
            if(gaming.socialView?.editing){gaming.socialView.submit("name","Alex");return false}
            return gaming.community.person.name==="Alex" && gaming.community.page==="avatar" &&
                gaming.socialView?.sheet.selected?.id==="back" && !gaming.community.person.picture
        }
        if(name==="firstSelect"){
            if(gaming.community.page==="avatar"){input(0);return false}
            return gaming.community.page==="profiles" && !gaming.socialView.sheet.selected?.disabled
        }
        if(name==="firstHome"){
            if(gaming.community.visible){input(0);return false}
            return gaming.browser?.home && !gaming.community.signingIn
        }
        if(name==="firstCancel"){
            if(!gaming.entry){
                gaming.entry=gaming.browser.game
                gaming.starting=true
                gaming.openingEntry=gaming.entry
                gaming.opening=true
                return false
            }
            if(!Controllers.waitingForGame || Controllers.remote!=="navigate")return false
            input(1)
            return !gaming.entry && !gaming.opening && !gaming.starting && gaming.library
        }
        if(name==="quickGuide") {
            if(!Controllers.devices.length) {
                Controllers.backendDevices=[{id:8110,player:1,name:"DualSense",battery:84,
                    connection:"Bluetooth",family:"PlayStation",buttons:[0,1,2,3,4,5,6,9,10],mapped:true}]
            }
            Controllers.method="controller"
            if(!Controllers.page){Controllers.dispatch(104,1);return false}
            return !!gaming.browser && !gaming.startingConsole && gaming.session.prepared && gaming.immersive && !gaming.browser.busy
        }
        if(name==="saveCapture") {
            CaptureState.enabled=true
            if(!CaptureState.workerReady)return false
            if(gaming.overlay) {
                const nav=gaming.overlay.navigator
                const action=nav.targets().find(button=>button.symbol==="capture")
                if(action && nav.select(action))nav.activate()
                return false
            }
            return !Controllers.page && !CaptureState.busy && screenshot.endsWith("/GamingCheck.png")
        }
        if(name==="overlayLibrary") {
            if(gaming.overlay) {gaming.overlay.leave("library");return false}
            return !!gaming.browser && gaming.browser===retainedLibrary && !gaming.browser.busy && !Controllers.pageTrail.length
        }
        if(name==="cancelCapture" || name==="testCapture") {
            if(gaming.overlay) {
                // Keep the real worker stopped and observe the command queued for it.
                CaptureState.restartReady=false
                CaptureState.enabled=true
                gaming.overlay.captureScreen()
                if(name==="cancelCapture"){gaming.locked=true;gaming.locked=false}
                eventStart=Date.now()
                return false
            }
            if(!eventStart || Date.now()-eventStart<300) return false
            const ok=!Controllers.page && !Controllers.pageTrail.length &&
                (name==="cancelCapture" ? !CaptureState.busy : CaptureState.busy && CaptureState.pendingMode==="fullscreen")
            if(ok)CaptureState.enabled=false
            return ok
        }
        if(name==="overlayBack") {
            if(gaming.overlay){input(5);return false}
            shell.panelFixture=false
            return !!gaming.browser?.game && gaming.browser===retainedLibrary && !gaming.browser.busy && !gaming.overlayFromLibrary
        }
        if(name.startsWith("safety")){
            const lib=gaming.browser, e=lib?.editor, m=e?.sheet
            if(!e || lib.busy || lib.failed)return false
            if(name==="safetyTitle"){
                if(!e.typing){input(0);return false}
                return e.typing.text===e.game.name
            }
            if(name==="safetyBlank") {
                if(e.typing){e.typing.selectAll();input(2);input(6);return false}
                return !e.titleText && e.hasChanges
            }
            if(name==="safetyReject"){
                if(e.failed)return e.section===0 && m.selected?.id==="name" && !!e.errorText && !!e.game.name
                input(e.page==="save"?0:3)
                return false
            }
            if(name==="safetyRestore"){
                if(e.page!=="restore"){input(2);return false}
                return m.selected?.id==="cancel"
            }
            if(name==="safetyRecovered"){
                if(e.page==="restore"){input(m.selected?.id==="restoreNow"?0:12);return false}
                return e.page==="menu" && e.titleText===e.game.name && !e.hasChanges
            }
            if(name==="safetyChange"){
                if(e.hasChanges)return e.page==="section" && e.game.name!==e.titleText
                if(e.typing){input(0);input(6);return false}
                input(0);return false
            }
            if(name==="safetyExit"){
                if(e.page!=="discard"){input(1);return false}
                return m.selected?.id==="cancel"
            }
            if(name==="safetyKeep"){
                if(e.page==="discard"){input(0);return false}
                return e.page==="menu" && e.hasChanges
            }
            if(name==="safetyDiscard"){
                if(lib.editing){input(m.selected?.id==="discard"?0:12);return false}
                return !lib.editing && !!lib.game
            }
            if(name==="safetyClean"){
                if(!lib.editing){lib.run("edit");return false}
                if(e.hasChanges || !e.titleText || e.titleText!==lib.game.name)return false
                input(1)
                return !lib.editing
            }
            if(name==="safetySource"){
                if(lib.editing){input(0);return false}
                return gaming.shop?.mode==="accounts"
            }
            if(name==="safetyAccountBack"){
                if(gaming.shop){input(1);return false}
                return !lib.covered
            }
            if(name==="safetySelectApp"){
                if(!lib.editing){
                    if(lib.game?.name!=="River demo"){
                        const i=lib.filtered.findIndex(g=>g.name==="River demo")
                        if(i<0)return false
                        if(!lib.applicationPicker)return false
                        input(12)
                        return false
                    }
                    input(0);return false
                }
                return e.game.name==="River demo" && e.fields().includeApp && !e.editableLaunch
            }
            if(name==="safetySaveApp"){
                if(lib.editing){input(e.page==="save"?0:3);return false}
                return !lib.browsingApps && lib.tab===1 && lib.game?.name==="River demo"
            }
            if(name==="safetyAppList")return lib.games.filter(g=>g.name==="River demo" && g.includeApp).length===1
            if(name==="safetyHome"){
                if(!lib.home){input(1);return false}
                return !lib.editing
            }
            return false
        }
        if(name==="tuneMissingProton"){
            const lib=gaming.browser
            if(!lib?.game || lib.busy || lib.game.available)return false
            if(!lib.editing){input(0);return false}
            return lib.editor.page==="missingProton" && lib.editor.sheet.selected?.id==="chooseVersion" && !lib.editor.hasChanges
        }
        if(name.startsWith("tune")){
            if(name==="tuneProfiles" && gaming.padPanel)return gaming.padPanel.section==="profiles" &&
                !!gaming.padPanel.device && Controllers.pageTrail.includes("library")
            if(name==="tuneProfileBack" && gaming.padPanel)return false
            const lib=gaming.browser, e=lib?.editor, menu=e?.sheet
            if(!e || lib.busy || lib.failed || e.failed)return false
            function pick(id){
                if(!menu.rows.some(r=>r.id===id))return false
                input(menu.selected?.id===id?0:12)
                return false
            }
            if(name==="tuneInfo"){
                if(e.page==="menu")return pick("section:0")
                return e.section===0 && e.page==="section" && menu.selected?.id==="name" && !e.hasChanges
            }
            if(name==="tuneGalleryBack") {
                if(e.galleryOpen){input(1);return false}
                if(e.galleryImages.length && shell.choice===0) {
                    if(menu.selected.id==="gallery")shell.choice=1
                    return pick("gallery")
                }
                return !e.galleryOpen && (!e.galleryImages.length || menu.selected?.id==="gallery")
            }
            if(name==="tuneLaunch"){
                if(e.section===0){input(10);return false}
                return e.section===1 && menu.selected?.id==="program"
            }
            if(name==="tuneArguments")return e.page==="arguments"?menu.selected?.id==="addEntry":pick("arguments")
            if(name==="tuneArgText")return e.typing?e.writing.multiline:pick("editLines")
            if(name==="tuneArgsFilled"){
                if(!e.typing)return false
                if(!e.typing.text){input(0);input(102);input(0);return false}
                return e.typing.text.split("\n").length===2
            }
            if(name==="tuneArgsKept"){
                if(e.typing){input(6);return false}
                return e.hasChanges && e.fields().arguments.split("\n").length===2
            }
            if(name==="tuneArgEdit")return e.typing?e.writing.kind==="value" && e.writing.position===0:pick("entry:0")
            if(name==="tuneArgChanged"){
                if(e.typing){input(101);input(0);input(6);return false}
                return menu.selected?.id==="entry:0" && e.fields().arguments.split("\n")[0].length===3
            }
            if(name==="tuneArgSort"){
                if(!menu.reorderMode)return pick("sortEntries")
                if(menu.index===0){input(12);return false}
                return menu.index===1 && menu.selected.value.length===3 && e.fields().arguments.split("\n")[0].length===3
            }
            if(name==="tuneArgCancel" || name==="tuneArgDone"){
                const cancel=name==="tuneArgCancel"
                if(menu.reorderMode){input(cancel?1:0);return false}
                return menu.index===(cancel?0:1) && e.fields().arguments.split("\n")[menu.index].length===3
            }
            if(name==="tuneArgAdd"){
                if(e.typing){input(0);input(6);return false}
                return menu.selected?.id==="entry:2" || pick("addEntry")
            }
            if(name==="tuneArgRemove"){
                if(menu.selected?.id==="entry:2"){input(2);return false}
                return menu.index===1 && e.fields().arguments.split("\n").length===2
            }
            if(name==="tuneArgsClose" || name==="tuneEnvClose"){
                if(e.page!=="section"){input(1);return false}
                return menu.selected?.id===(name==="tuneArgsClose"?"arguments":"env")
            }
            if(name==="tuneEnv")return e.page==="env"?menu.selected?.id==="addEntry":pick("env")
            if(name==="tuneVariables")return e.page==="variable"?menu.selected?.id==="variable:DXVK_HUD":pick("addEntry")
            if(name==="tuneVariableValue")return e.typing?e.writing.name==="DXVK_HUD":pick("variable:DXVK_HUD")
            if(name==="tuneEnvAdded"){
                if(e.typing){input(0);input(6);return false}
                return e.page==="env" && menu.selected?.id==="entry:0" && /^DXVK_HUD=.$/.test(e.fields().launch.environment)
            }
            if(name==="tuneEnvEdit")return e.typing?e.writing.name==="DXVK_HUD" && e.typing.text.length===1:pick("entry:0")
            if(name==="tuneEnvKept"){
                if(e.typing){input(0);input(1);return false}
                return /^DXVK_HUD=.$/.test(e.fields().launch.environment)
            }
            if(name==="tuneCustomName"){
                if(e.page==="env")return pick("addEntry")
                if(e.typing)return e.writing.kind==="name"
                return !menu.rows.some(r=>r.id==="variable:DXVK_HUD") && pick("custom")
            }
            if(name==="tuneInvalidName"){
                if(!e.typing)return false
                if(!e.typing.text){e.typing.text="PATH";input(6);return false}
                return e.writing.kind==="name" && e.typing.text==="PATH"
            }
            if(name==="tuneCustomValue"){
                if(!e.typing)return false
                if(e.writing.kind==="name"){e.typing.text="dxvk_log_level";input(6);return false}
                return e.writing.name==="DXVK_LOG_LEVEL" && e.typing.text===""
            }
            if(name==="tuneCustomSaved"){
                if(e.typing){e.typing.text="warn";input(6);return false}
                return e.page==="env" && menu.selected?.id==="entry:1" && e.fields().launch.environment.endsWith("DXVK_LOG_LEVEL=warn")
            }
            if(name==="tuneEnvBulk")return e.typing?e.writing.multiline:pick("editLines")
            if(name==="tuneEnvInvalid"){
                if(!e.typing)return false
                if(e.typing.text!=="LANG"){
                    e.typing.text="LANG";input(6);return false
                }
                return e.writing.multiline && e.fields().launch.environment.endsWith("DXVK_LOG_LEVEL=warn")
            }
            if(name==="tuneEnvEmpty"){
                if(e.typing){e.typing.text="LANG=";input(6);return false}
                return e.fields().launch.environment==="LANG=" && menu.selected?.label==="LANG"
            }
            if(name==="tuneEnvClear")return !e.fields().launch.environment || pick("clearEntries")
            if(name==="tuneEnvRestore")return !e.fields().launch.environment && !menu.rows.some(row=>row.id==="restoreEntries") && e.hasChanges
            if(name==="tuneControls"){
                if(e.section===1){input(10);return false}
                return e.section===2 && menu.selected.id==="profile"
            }
            if(name==="tuneChooseProfile")return e.page==="profiles"?menu.selected?.id==="apply:":pick("profile")
            if(name==="tuneProfiles")return pick("editProfiles")
            if(name==="tuneProfileBack")return !!lib.visible && lib.editing && e.section===2 && e.page==="profiles" && menu.selected?.id==="editProfiles" && e.hasChanges
            if(name==="tuneUseProfile")return e.page==="section"?menu.selected?.id==="profile" && e.hasChanges:pick("apply:")
            if(name==="tuneOutput")return e.page==="routing"?menu.selected?.id==="direct" && !e.routePanel.managed:pick("manage")
            if(name==="tuneCheck"){
                const row=menu.rows.find(r=>r.id==="check")
                if(row?.value===I18n.tr("Check"))return pick("check")
                return row?.value===I18n.tr("Unavailable") && !e.routePanel.managed
            }
            if(name==="tuneManaged")return e.routePanel.managed?menu.rows.some(r=>r.id==="map"):pick("managed")
            if(name==="tuneMapping")return e.page==="map"?menu.selected.id==="origin":pick("map")
            if(name==="tuneInputs")return e.page==="source"?menu.selected?.id==="pick:button:South":pick("origin")
            if(name==="tuneOrigin")return e.page==="map"?menu.selected.id==="origin":pick("pick:button:South")
            if(name==="tuneTypes")return e.page==="binding"?menu.selected?.id==="pick:default":pick("mapped")
            if(name==="tuneKeys")return e.page==="map"?e.routePanel.group==="key":pick("pick:key")
            if(name==="tuneModifier"){
                if(e.page==="modifier")return pick("pick:LeftCtrl")
                if(!e.routePanel.modifier)return pick("modifier")
                return e.routePanel.modifier==="LeftCtrl"
            }
            if(name==="tuneTargets")return e.page==="target"?menu.selected?.id==="pick:A" &&
                !menu.rows.some(r=>r.id==="pick:LeftCtrl"):pick("output")
            if(name==="tuneAssigned")return e.page==="map"?e.fields().outputs["button:South"]==="key:LeftCtrl+B":pick("pick:B")
            if(name==="tuneRecord")return e.page==="recordKeys"?menu.centered && menu.selected.id==="cancel" && !e.detected:pick("recordKeys")
            if(name==="tuneRejectKeys"){
                if(!e.keyRejected)menu.captureKey({key:Qt.Key_A,modifiers:Qt.MetaModifier})
                return e.keyRejected && !e.detected && !menu.rows.some(r=>r.id==="useKeys")
            }
            if(name==="tuneReadKeys" || name==="tuneReadAgain"){
                if(e.page==="map")return pick("recordKeys")
                if(!e.detected)menu.captureKey({key:Qt.Key_S,modifiers:Qt.ControlModifier|Qt.ShiftModifier})
                return e.detected==="LeftCtrl+LeftShift+S" && menu.selected?.id==="useKeys" &&
                       e.fields().outputs["button:South"]==="key:LeftCtrl+B"
            }
            if(name==="tuneCancelKeys"){
                if(e.page==="recordKeys"){input(1);return false}
                return e.page==="map" && menu.selected.id==="recordKeys" && e.fields().outputs["button:South"]==="key:LeftCtrl+B"
            }
            if(name==="tuneCommitKeys")return e.page==="map"?e.fields().outputs["button:South"]==="key:LeftCtrl+LeftShift+S":pick("useKeys")
            if(name==="tuneRestoreKey")return !e.routePanel.rules?menu.selected.id==="origin":pick("restoreInput")
            if(name==="tuneMapped"){
                if(menu.selected?.id!=="mapped"){input(12);return false}
                if(e.routePanel.group==="default"){input(14);return false}
                return e.fields().outputs["button:South"]==="button:South"
            }
            if(name==="tuneClearQuestion"){
                if(e.page==="map")return pick("clearMap")
                return e.page==="clearMap" && menu.selected?.id==="cancel" && e.routePanel.rules===1
            }
            if(name==="tuneClearCancel"){
                if(e.page==="clearMap")return pick("cancel")
                return e.page==="map" && e.routePanel.rules===1
            }
            if(name==="tuneReset"){
                if(e.page==="clearMap")return pick("clearNow")
                if(e.routePanel.rules)return pick("clearMap")
                return e.page==="map" && menu.selected.id==="origin"
            }
            if(name==="tuneOriginal"){
                if(e.page==="map"){input(1);return false}
                if(e.routePanel.managed)return pick(e.page==="routing"?"direct":"manage")
                return !e.fields().managed && !Object.keys(e.fields().outputs).length
            }
            if(name==="tuneRuntime"){
                if(e.section===2){input(10);return false}
                return e.section===3 && menu.selected.id==="engine"
            }
            if(name==="tuneRunners")return e.page==="runners"?menu.selected?.id==="run:native":pick("engine")
            if(name==="tunePrefix")return e.page==="prefix"?menu.selected?.id==="defaultPath":pick("prefix")
            if(name==="tuneDefaultPath")return e.page==="section"?menu.selected?.id==="prefix" && !e.fields().launch.prefix:pick("defaultPath")
            if(name==="tuneWinePath")return e.page==="wine"?menu.selected?.id==="defaultPath":pick("wine")
            if(name==="tuneWineBack"){
                if(e.page==="wine"){input(1);return false}
                if(menu.selected?.id!=="engine"){input(11);return false}
                return e.page==="section" && !e.fields().launch.wineBinary
            }
            if(name==="tuneVersions")return e.page==="protonVersions"?menu.selected?.id==="version:":pick("version")
            if(name==="tuneAuto")return e.page==="section"?menu.selected?.id==="version" && !e.fields().launch.versionId:pick("version:")
            if(name==="tuneAdvanced")return e.page==="advanced"?menu.selected?.id==="logging":pick("advanced")
            if(name==="tuneResetProton"){
                if(!shell.changedProtonFlag){
                    input(0)
                    shell.changedProtonFlag=!!e.fields().launch.protonLog
                    return false
                }
                if(e.fields().launch.protonLog)return pick("resetProton")
                return menu.selected?.id==="logging"
            }
            if(name==="tuneAdvBack"){
                if(e.page==="advanced"){input(1);return false}
                return e.page==="section" && menu.selected?.id==="advanced" && !e.fields().launch.protonLog
            }
            if(name==="tuneScope"){
                if(e.section===3){e.runtimePanel.runtime="native";input(10);return false}
                if(e.page==="scope")return menu.selected?.id==="gamescope"
                if(!e.fields().launch.gameMode)return pick("performance")
                return pick("scope")
            }
            if(name==="tuneScopeOn"){
                if(!e.fields().launch.gamescope)return pick("gamescope")
                return menu.rows.some(r=>r.id==="resolution") && menu.rows.some(r=>r.id==="scale")
            }
            if(name==="tuneGE")return e.page==="proton"?menu.selected.id==="protonQuery":pick("proton")
            if(name==="tuneFixProton"){
                if(e.page==="missingProton")return pick("chooseVersion")
                return e.runtimePanel.usesProton && e.versions.length===2 && !e.hasChanges &&
                    e.page==="protonVersions" && menu.rows[1].disabled
            }
            if(name.startsWith("tuneGE") && name!=="tuneGEBack"){
                const installer=e.runtimePanel.manager
                if(name==="tuneGEList"){
                    if(installer.busy)return false
                    if(!installer.release)return pick("protonQuery")
                    return !installer.decision && menu.selected?.id==="protonVersion" &&
                        menu.rows.some(r=>r.id==="verification" && r.disabled) && installer.target==="umu"
                }
                if(name==="tuneGEStart"){
                    if(installer.busy)return menu.leadingDecision && menu.selected?.id==="protonCancel"
                    return pick("protonInstall")
                }
                if(name==="tuneGECancel"){
                    if(installer.busy){
                        if(!installer.canceling)input(1)
                        return false
                    }
                    return !installer.error && !installer.installed && !e.fields().launch.versionId && e.versions.length===2
                }
                if(name==="tuneGEFail"){
                    if(installer.busy)return false
                    if(!installer.error)return pick("protonInstall")
                    return installer.error==="checksum" && menu.selected?.id==="retryRelease" && !e.fields().launch.versionId
                }
                if(name==="tuneGERetry"){
                    if(installer.error)return pick("retryRelease")
                    return installer.busy && !installer.canceling && menu.leadingDecision
                }
                if(name==="tuneGEReady")return !installer.busy && installer.canUse && menu.selected?.id==="protonUse" &&
                    !e.fields().launch.versionId && e.versions.length===3
                if(name==="tuneGEUse"){
                    if(e.page==="proton")return pick("protonUse")
                    return e.page==="section" && menu.selected?.id==="version" && !!e.fields().launch.versionId && e.hasChanges
                }
                if(name==="tuneGESelected"){
                    if(e.page==="section")return pick("version")
                    return e.page==="protonVersions" && menu.selected?.id==="version:"+e.fields().launch.versionId &&
                        menu.selected.label.startsWith("GE-Proton11-19")
                }
            }
            if(name==="tuneGEBack"){
                if(e.page==="proton"){input(1);return false}
                return e.page==="section" && !e.runtimePanel.manager.busy
            }
            if(name==="tuneMenu"){
                if(e.page==="section"){input(1);return false}
                return e.page==="menu" && !e.hasChanges && e.fields().arguments.split("\n").length===2
            }
            if(name==="tuneClose"){
                if(lib.editing){input(1);return false}
                return !lib.editing && !!lib.game
            }
            if(name==="tuneApps")return lib.browsingApps ?
                lib.filtered.some(g=>g.name==="River demo") && !lib.filtered.some(g=>g.name==="QuickGaming"):pick("desktop")
            if(name==="tuneCancel") {
                if(lib.browsingApps){input(1);return false}
                if(!lib.editing){lib.editNew();return false}
                return e.page==="newGame"
            }
            if(name==="tuneFolders" || name==="tuneProgram"){
                if(e.filePicker)return e.filePicker.consoleMode && e.filePicker.kind===(name==="tuneFolders"?"folder":"file")
                if(!lib.editing){lib.editNew();return false}
                if(e.page==="section" || e.page==="menu"){input(1);return false}
                return pick(name==="tuneFolders"?"folder":"exe")
            }
            if(name==="tuneFileClose" || name==="tuneFolderClose"){
                if(e.filePicker){input(1);return false}
                return e.page==="newGame" && !e.hasChanges
            }
            if(name==="tuneEmptyBack"){
                if(lib.editing || !lib.home){input(1);return false}
                return lib.home && !!lib.game
            }
            return false
        }
        if(name==="deskInfo") {
            if(!gaming.browser?.game || gaming.browser.busy)return false
            if(!gaming.browser.editing) {input(6);return false}
            return gaming.browser.editor.section===0
        }
        if(name==="editTitle") {
            const editor=gaming.browser?.editor
            if(!editor)return false
            if(!editor.typing){input(0);return false}
            if(editor.typing.text==="Alpine Echo") {
                input(12)
                input(12)
                input(0)
            }
            return /[ÁÀÂÃÉÊÍÓÔÕÚ]/.test(editor.typing.text)
        }
        if(name==="symbols") {
            if(!gaming.browser?.editor?.typing)return false
            input(4);input(0)
            return gaming.browser.editor.typing.text.includes("1")
        }
        if(name.startsWith("preferencesGame")) {
            if(!gaming.padPanel) {
                if(gaming.browser)gaming.browser.go(4)
                return false
            }
            const panel=gaming.padPanel
            if(panel.section!=="gaming") {
                const target=panel.navigator.targets().find(item=>item.label==="QuickGaming")
                if(!target)return false
                panel.navigator.select(target)
                panel.padAction(0)
                return false
            }
            const nav=panel.navigator
            const cache=nav.targets().find(item=>item.label==="Artwork cache")
            const previews=nav.targets().find(item=>item.label==="Play silent previews")
            if(!previews)return false
            if(name==="preferencesGame")return nav.targets().length>=8 && !!nav.current
            if(name==="preferencesGameVideo") {
                nav.select(previews)
                if(!previews.checked)panel.padAction(0)
                return !!previews.checked && nav.targets().some(item=>item.label==="Repeat preview")
            }
            if(name==="preferencesGameCache") {
                if(!cache)return false
                nav.select(cache)
                if(cache.buttonText!=="Confirm")panel.padAction(0)
                return cache.buttonText==="Confirm"
            }
            if(name==="preferencesGameClear") {
                if(cache?.buttonText==="Confirm")panel.padAction(0)
                return !cache && !!previews.checked
            }
        }
        if(name==="preferencesReturn") {
            if(gaming.padPanel){gaming.padPanel.padAction(1);return false}
            return !!gaming.browser?.game && !gaming.browser.busy && !gaming.browser.game.artCached
        }
        if(/^app[A-Z]/.test(name)) {
            const editor=gaming.browser?.editor
            if(!editor || gaming.browser.busy)return false
            const runtime=editor.runtimePanel
            if(name==="appGallery") {
                if(!editor.galleryImages.length)return false
                if(!editor.galleryOpen) {
                    const target=editor.actions.findIndex(item=>item.glyph==="image")
                    if(target<0)return false
                    for(let i=0;i<target;i++)input(12)
                    input(0)
                }
                return editor.galleryOpen && editor.galleryView?.index===0
            }
            if(name==="appGalleryNext") {
                if(editor.galleryView?.index===0)input(14)
                return editor.galleryView?.index===1
            }
            if(name==="appGalleryBack") {
                if(editor.galleryOpen)input(1)
                return editor.current?.glyph==="image"
            }
            if(name==="appAdd") {
                if(!gaming.browser.editing) {gaming.browser.editNew();return false}
                return !editor.game && editor.runtimeInfo.fps?.length>0
            }
            if(name==="appVerify") {
                if(!gaming.browser.editing) {gaming.browser.run("edit");return false}
                const fields=editor.fields()
                if(editor.section!==4)editor.switchSection(4)
                return fields.launch.gamescope && fields.launch.fps===60 && fields.steamId==="383870" &&
                    fields.launch.scale==="fsr" && fields.launch.gameMode && fields.launch.resolution==="1280x720"
            }
            if(name==="appSave") {
                if(gaming.browser.editing) {input(6);input(0);return false}
                return true
            }
            if(!gaming.browser.editing)return false
            if(name==="appBrowse") {
                if(editor.section!==1) {editor.switchSection(1);return false}
                if(!editor.filePicker) {if(!editor.current?.browse)input(12);input(0);return false}
                return editor.filePicker.count>0
            }
            if(name==="appWine") {
                if(editor.filePicker){input(1);return false}
                if(editor.section!==3){editor.switchSection(3);return false}
                if(editor.page==="runners"){input(editor.sheet.selected?.id==="run:wine"?0:12);return false}
                if(runtime.runtime==="native")input(14)
                return runtime.usesWine && editor.fields().launch.runtime==="wine"
            }
            if(name==="appProton") {
                if(runtime.usesWine)input(14)
                return runtime.usesProton && editor.fields().launch.runtime==="proton"
            }
            if(name==="appGE") {
                editor.focusControl(runtime.manager.controls[0],true)
                return editor.current===runtime.manager.controls[0]
            }
            if(name==="appPerformance") {
                if(editor.page==="scope"){input(1);return false}
                return editor.section===4 && editor.sheet.selected?.id==="scope" && editor.fields().launch.gamescope && editor.fields().launch.gameMode
            }
            if(name==="appScaling") {
                const launch=editor.fields().launch
                function change(id,code){
                    input(editor.sheet.selected?.id===id?code:12)
                    return false
                }
                if(launch.resolution!=="1280x720")return change("resolution",14)
                if(launch.scale!=="fsr")return change("scale",13)
                if(launch.fps!==60)return change("fps",14)
                if(!launch.fullscreen)return change("fullscreen",0)
                return launch.fps===60 && launch.resolution==="1280x720" && launch.scale==="fsr" && launch.fullscreen && launch.gameMode
            }
            if(name==="appArtwork") {
                if(editor.section!==5){editor.switchSection(5);return false}
                editor.artworkPanel.externalId="383870"
                return editor.fields().steamId==="383870"
            }
            if(name==="appBanner") {
                const field=editor.artworkPanel.fields[2]
                editor.focusControl(field,true)
                return editor.current===field
            }
            if(name==="appBack") {input(1);return !gaming.browser.editing}
        }
        if(name==="editorLaunch") {
            if(gaming.browser?.editor?.typing)input(1)
            if(gaming.browser?.editor?.section===0)input(10)
            return gaming.browser?.editor?.section===1
        }
        if(name==="editorBack") {
            if(gaming.browser?.editing)input(1)
            return !gaming.browser?.editing && gaming.browser?.game?.name==="Alpine Echo"
        }
        if(name==="installed") {
            if(!gaming.browser)return false
            const b=gaming.browser
            if(b.tab!==1)b.go(1)
            if(b.tool<0){input(2);input(0)}
            return b.filter===2 && b.filtered.length>0 && b.filtered.every(g=>g.installed && !g.hidden)
        }
        if(name==="preserveSelection") {
            if(Controllers.page==="controllers")return true
            if(!gaming.browser)return false
            if(gaming.browser.tool>=0)input(1)
            input(14)
            if(gaming.browser.game?.uid!=="manual:1")return false
            gaming.browser.go(4)
            return Controllers.page==="controllers"
        }
        if(name==="selectionBack") {
            if(Controllers.page==="controllers"){gaming.back();return false}
            if(!gaming.browser || gaming.browser.busy)return false
            return gaming.browser.tab===1 && gaming.browser.filter===2 && gaming.browser.game?.uid==="manual:1"
        }
        if(name==="mediaReturn") {
            const b=gaming.browser
            if(!b || b.busy)return false
            if(b.tab!==0){input(1);return false}
            return !b.mediaLanding && !gaming.audio.running && !b.covered
        }
        if(name==="media") {
            if(!gaming.browser)return false
            if(gaming.browser.tab!==3)gaming.browser.go(3)
            return gaming.browser.filtered.some(g=>g.uid==="manual:6")
        }
        if(name==="chooseMedia") {
            const b=gaming.browser
            if(!b || b.busy)return false
            if(!b.browsingMedia){input(4);input(0);return false}
            return b.filtered.some(g=>g.uid==="desktop:QuickintoshPlayer") && !b.filtered.some(g=>g.uid==="manual:6")
        }
        if(name==="selectMedia" || name==="disableMedia" || name==="enableMedia"){
            const b=gaming.browser, picker=b?.applicationPicker
            if(!picker || b.busy || b.failed || b.editing)return false
            if(picker.selected?.id!=="desktop:QuickintoshPlayer"){input(12);return false}
            const selected=name!=="disableMedia"
            if(picker.selected.toggle!==selected){input(0);return false}
            return b.game?.uid===picker.selected.id && b.game.media===selected &&
                b.games.some(g=>g.uid==="desktop:QuickintoshPlayer" && g.media)===selected && highlightVisible(picker)
        }
        if(name==="saveMedia"){
            const b=gaming.browser
            if(!b || b.busy)return false
            if(!b.editing){input(2);return false}
            return b.editor.game?.uid==="desktop:QuickintoshPlayer" && b.editor.media && !b.editor.hasChanges
        }
        if(name==="mediaKeep"){
            const b=gaming.browser
            if(b?.editing || b?.browsingMedia){input(1);return false}
            return b?.tab===3 && b.mediaHome && b.filtered.some(g=>g.uid==="desktop:QuickintoshPlayer" && g.media)
        }
        if(name==="lastCover" || name==="thirdRow") {
            const app=gaming.browser, grid=app?.coverGrid
            if (!grid?.currentItem || !grid.count || app.busy) return false
            const target=name==="thirdRow"?Math.min(grid.count-1,grid.columns*2):grid.count-1
            if (grid.currentIndex<target) {
                input(grid.currentIndex+grid.columns<=target ? 12:14)
                return false
            }
            const y=grid.currentItem.mapToItem(grid,0,0).y
            return grid.currentIndex===target && y>=-1 && y+grid.currentItem.height <= app.readableHeight+1
        }
        if(name==="arrange") {
            if(!gaming.browser || gaming.browser.home)return false
            if(gaming.browser.tool<0)input(4)
            return gaming.browser.tool===0
        }
        if(name==="arranged") {
            if(!gaming.browser || gaming.browser.tool<0)return !!gaming.browser?.posters
            if(gaming.browser.tools?.page==="organize" && !gaming.browser.posters) {
                if(gaming.browser.tools.sheet.selected?.id!=="view")input(12)
                else input(0)
                return false
            }
            if(gaming.browser.tools?.page==="view" && !gaming.browser.posters){input(0);return false}
            input(1)
            return gaming.browser.posters && gaming.browser.tool===-1
        }
        if(name==="posterGrid" || name==="wideGrid") {
            if(!gaming.browser || gaming.browser.tab!==1)return false
            SettingsPreferences.accessibility.gamingPosters=name==="posterGrid"
            return gaming.browser.posters===(name==="posterGrid")
        }
        if(name==="browseArt") {
            if(!gaming.browser || gaming.browser.tab!==1)return false
            if(gaming.browser.game?.uid!=="manual:1")input(14)
            return gaming.browser.game?.uid==="manual:1"
        }
        if(name==="videoFrame") {
            const lib=gaming.browser
            if(!lib?.game?.video || lib.busy || !lib.present || !lib.prefs.gamingVideos)return false
            // The preference stays enabled in the solid and high-contrast
            // runs. Confirm the player stays unloaded past its start delay.
            if(!GameImages.enabled || lib.prefs.reduceMotion) {
                if(lib.previewPlaying || lib.previewLoaded)return false
                if(!videoObservation)videoObservation=Date.now()
                return Date.now()-videoObservation>Math.max(600,Math.min(10000,lib.prefs.gamingPreviewDelay))+550
            }
            return lib.previewPlaying
        }
        if(name==="videoOff") {
            if(!gaming.browser)return false
            SettingsPreferences.accessibility.gamingVideos=false
            return !gaming.browser.previewPlaying
        }
        if(name==="stillArt")return !!gaming.browser?.game?.video && !gaming.browser.previewPlaying
        if(name==="recordOpening")return !!gaming.browser?.game && gaming.browser.home && !gaming.browser.busy
        if(name==="waitWrapper") {
            if(!gaming.session.isolatedTest || !gaming.session.prepared)return false
            if(!launchAttempted && gaming.browser?.game && !gaming.browser.busy) {
                // This fixture supplies the protected event channel only.
                // A real short-lived launcher exits without showing a window.
                launchAttempted=true
                gaming.session.ready=true
                gaming.browser.launch(gaming.browser.games.find(g=>g.uid==="manual:0"),true)
                return false
            }
            return launchAttempted && gaming.opening && gaming.awaitingWindow==="manual:0" &&
                !gaming.tracking && !gaming.gameVisible && !gaming.running.games.length &&
                Controllers.gameId==="manual:0" && Controllers.remote==="navigate"
        }
        if(name==="waitChoice"){
            gaming.checkHandoff()
            return gaming.openingVisible && gaming.openingScene?.caption==="" &&
                !gaming.choosing && !gaming.presentationChoices && !gaming.waitExpired && !gaming.running.games.length
        }
        if(name==="waitExpired"){
            gaming.windowTimeout()
            return gaming.waitExpired && gaming.presentationChoices?.selected?.id==="library"
        }
        if(name==="waitReturn"){
            if(gaming.presentationChoices){gaming.presentationChoices.navigate(1);return false}
            return !!gaming.browser?.game && !gaming.browser.busy && !gaming.gameVisible && !Controllers.gameId &&
                !gaming.awaitingWindow && !gaming.waitExpired && !gaming.browser.playing && !gaming.launchError &&
                Controllers.remote==="navigate" && gaming.session.prepared
        }
        if(name==="launchFailed" || name==="launchAgain"){
            if(!failedAttempted && gaming.browser?.game && !gaming.browser.busy) {
                failedAttempted=true
                gaming.browser.launch(gaming.browser.games.find(g=>g.uid==="manual:1"),true)
                return false
            }
            const crash=gaming.browser?.failureView
            return !!gaming.browser?.game && !gaming.browser.busy && !gaming.opening && crash?.reviewable &&
                crash.entry.uid==="manual:1" && crash.selected===0 && crash.settled && !Controllers.gameId &&
                Controllers.remote==="navigate" && !gaming.tracking && !gaming.awaitingWindow && !gaming.gameVisible && !gaming.running.games.length
        }
        if(name==="launchOther") {
            if(gaming.browser?.failureView?.selected===0){input(14);return false}
            return gaming.browser?.failureView?.selected===1
        }
        if(name==="launchReview") {
            const lib=gaming.browser
            if(!lib || lib.busy)return false
            if(lib.failureView){input(lib.failureView.selected===1?13:0);return false}
            return lib.editing && !lib.launchError && lib.editor.game?.uid==="manual:1" &&
                lib.editor.page==="section" && lib.editor.section===1 && lib.editor.sheet.activeFocus
        }
        if(name==="launchBack" || name==="launchDismiss") {
            const lib=gaming.browser
            if(!lib || lib.busy)return false
            if(lib.editing || lib.failureView){input(1);return false}
            if(!lib.launchError && lib.activeFocus && !gaming.entry){failedAttempted=false;return true}
            return false
        }
        if(name==="launchDelay")return !!gaming.openingScene?.waiting && !gaming.openingScene.failed && !gaming.gameVisible &&
            Controllers.route==="navigate" && gaming.openingScene.caption==="" && !gaming.browser
        if(name==="launchScene") {
            if(gaming.openingScene && Controllers.gameId)
                return gaming.tracking && !gaming.starting && !Controllers.page && Controllers.route==="navigate" && gaming.openingScene.caption==="" &&
                    gaming.openingScene.name===gaming.entry.name && !gaming.browser && gaming.openingScene.settled &&
                    !gaming.openingScene.waiting && (!GameImages.enabled || !gaming.entry.stills?.length ||
                    String(gaming.openingScene.backdrop)===String(gaming.entry.stills[0]))
            if(!gaming.starting && !Controllers.gameId && gaming.browser?.game && !gaming.browser.busy)input(0)
            return false
        }
        if(name==="launchReturn") {
            return !gaming.openingScene && !gaming.opening && !Controllers.gameId && !gaming.tracking &&
                gaming.browser?.game?.uid==="manual:0" && !gaming.browser.busy && Controllers.route==="navigate"
        }
        if(name==="missingWindow") {
            if(Controllers.gameId) {
                gaming.windowTimeout()
                return !Controllers.gameId && !Controllers.page
            }
            if(!gaming.browser || gaming.browser.busy)return false
            if(!gaming.starting)input(0)
            return false
        }
        if(name==="newOverlay") {
            if(!sampleWindow) {
                ShellConfig.options.wallpaper.path=catalogPhotos?photos+"0.webp":Quickshell.shellDir+"/assets/wallpapers/daniel-leone.jpg"
                sampleWindow=true;secondWindow=!catalogPhotos
                return false
            }
            if(!gaming.windows.length)return false
            if(!Controllers.devices.length) {
                Controllers.backendDevices=["DualSense","Xbox Wireless","8BitDo Pro","Steam Deck"].map((d,i)=>({
                    id:8800+i,player:i+1,name:d,battery:[82,45,15,-1][i],
                    connection:i===1?"USB":"Bluetooth",family:["PlayStation","Xbox","Nintendo","Steam"][i],
                    charging:i===1,buttons:[0,1,2,3],mapped:true}))
            }
            saved=Controllers.backendDevices
            if(!gaming.overlay) {shell.panelFixture=true;Controllers.open("overlay");return false}
            return gaming.overlay.navigator.targets().length>=10
        }
        if(name.startsWith("strip")) {
            const view=gaming.overlay,settings=gaming.browser?.preferences
            if(name==="stripConfig") {
                if(!settings || (!settings.editingShortcuts && settings.section!=="system"))return false
                if(!settings.editingShortcuts) {
                    const index=settings.menu.rows.findIndex(row=>row.id==="customize")
                    if(index<0)return false
                    settings.menu.index=index
                    input(0)
                    return false
                }
                return !settings.menu.visible
            }
            if(name==="stripReturn") {
                if(settings?.editingShortcuts){input(1);return false}
                return !!settings?.menu.visible && settings.menu.selected?.id==="customize"
            }
            if(!view?.immersive)return false
            const page=view.subview,keys=view.actions.map(row=>row.key)
            if(name==="stripPreview"){
                if(!view.section){view.openSection("customize");return false}
                return view.customizing && page?.rows.length===8 && page.selected.id==="progress"
            }
            if(name==="stripEnter"){
                if(!view.section){input(3);return false}
                return view.customizing && page?.rows.length===8 && page.selected.id==="progress"
            }
            if(name==="stripVerify"){
                if(!view.section){input(3);return false}
                return view.customizing && page?.rows[1]?.id==="social" && page.rows[2].id==="capture" &&
                    !page.rows[2].toggle && !keys.includes("capture")
            }
            if(name==="stripClose" || name==="stripRestored"){
                if(view.customizing){input(1);return false}
                return !view.section && keys[0]==="library" && keys[keys.length-1]==="exit" &&
                    keys[1]===(name==="stripClose"?"social":"capture") && view.selected===0
            }
            if(!view.customizing || !page)return false
            if(lastMusicStep!==name){
                lastMusicStep=name
                if(name==="stripHide"){input(12);input(0)}
                if(name==="stripMove"){input(2);input(12)}
                if(name==="stripCommit")input(0)
                if(name==="stripCancel"){input(2);input(11);input(1)}
                if(name==="stripRestore")input(3)
                return false
            }
            if(name==="stripHide")return page.selected?.id==="capture" && !page.selected.toggle && !keys.includes("capture")
            if(name==="stripMove")return page.moving && page.index===2 && page.selected?.id==="capture" &&
                !page.selected.toggle && page.rows[1].id==="social"
            if(name==="stripCommit" || name==="stripCancel" || name==="stripSave")
                return !page.moving && page.index===2 && page.selected?.id==="capture" && !page.selected.toggle &&
                    SettingsPreferences.accessibility.gamingShortcuts.startsWith("progress,social,-capture,")
            if(name==="stripRestore")return page.index===0 && page.rows.every(row=>row.toggle) &&
                !SettingsPreferences.accessibility.gamingShortcuts
            return false
        }
        if(name==="musicPanelWhite")return !!gaming.overlay?.playing && !gaming.overlay.counters &&
            !!MprisState.hasPlayer && MprisState.isPlaying && gaming.overlay.blocked &&
            !gaming.overlay.navigator.targets().some(b=>b.objectName==="quickgaming-award-progress")
        if(name.startsWith("keys")){
            const panel=gaming.overlay
            if(!panel?.playing || !panel.blocked || !panel.activeFocus)return false
            const focused=()=>panel.navigator.targets().find(t=>t.activeFocus)?.objectName
            const music=panel.section==="music"
            const box=panel.section==="inbox"?panel.subview:null
            if(name==="keysMusic" || name==="keysSilence") {
                const expected=name==="keysMusic"?"music":"inbox"
                if(!panel.section) {
                    if(panel.actions[panel.selected]?.key!==expected)keyClick(Qt.Key_Right)
                    else keyClick(Qt.Key_Return)
                    return false
                }
                if(panel.section!==expected)return false
                if(expected==="music")return focused()==="quickgaming-play" && panel.subview?.tracks.length===8
                if(!box || box.messages.length!==3 || !box.canDismiss)return false
            }
            const keys={keysPause:Qt.Key_Return,keysResume:Qt.Key_Return,keysQueue:Qt.Key_F,
                 keysDown:Qt.Key_Down,keysUp:Qt.Key_Up,keysReturn:Qt.Key_Escape,keysHome:Qt.Key_Escape,
                 keysNext:Qt.Key_PageDown,keysPrevious:Qt.Key_PageUp,keysLoud:Qt.Key_S,keysSilence:Qt.Key_S,
                 keysDismiss:Qt.Key_F,keysBack:Qt.Key_Escape}
            if(lastMusicStep!==name) {
                if(name==="keysSilence")initialQuiet=NotifService.dndEnabled
                if(!keyClick(keys[name]))return false
                lastMusicStep=name
                return false
            }
            if(name==="keysPause")return music && !MprisState.isPlaying
            if(name==="keysResume")return music && MprisState.isPlaying
            if(name==="keysQueue" || name==="keysUp" || name==="keysPrevious")
                return panel.subview?.showingQueue && focused()==="quickgaming-queue-0"
            if(name==="keysDown")return focused()==="quickgaming-queue-1"
            if(name==="keysNext")return panel.subview?.pageIndex===1 && focused()==="quickgaming-queue-"+panel.subview.pageSize
            if(name==="keysReturn")return music && !panel.subview?.showingQueue && focused()==="quickgaming-play"
            if(name==="keysSilence")return NotifService.dndEnabled!==initialQuiet
            if(name==="keysLoud")return NotifService.dndEnabled===initialQuiet
            if(name==="keysDismiss")return box?.messages.length===2 && focused()==="quickgaming-message-0"
            return !panel.section
        }
        if(name==="musicPanelScene")return !!gaming.overlay?.playing && gaming.overlay.live?.seconds>=1 &&
            gaming.overlay.counters?.done===57 && gaming.overlay.counters.total===89 &&
            MprisState.trackTitle==="Midnight City" &&
            MprisState.trackArtist==="M83" && MprisState.isPlaying && !!MprisState.nativeArtUrl
        if(name==="playerScene" || name==="queueScene" || name==="restoreScene") {
            const panel=gaming.overlay
            if(!panel?.playing || !panel.blocked)return false
            if(panel.customizing){panel.back();return false}
            if(!panel.section){panel.choose("music");return false}
            const music=panel.subview
            if(!panel.wideMusic || music?.tracks.length!==5 || !music.watching || MprisState.positionWatchers<1 ||
                music.queue.player!==MprisState.activePlayer.dbusName)return false
            if(name==="queueScene") {
                if(!music.showingQueue){music.shortcut(2);return false}
                return music.pageIndex===0 && music.tracks[0].title==="The Less I Know the Better"
            }
            if(name==="restoreScene" && music.showingQueue){panel.back();return false}
            return !music.showingQueue && music.title==="Midnight City"
        }
        if(name==="resumeScene") {
            if(gaming.overlay){gaming.overlay.back();return false}
            return !Controllers.page && gaming.gameVisible && gaming.activeWindow===gaming.attachedHandle &&
                MprisState.positionWatchers===0 && !Object.keys(ShelfState.queueObservers).some(k=>k.startsWith("quickgaming-"))
        }
        if(["mappedPause","mappedResume","mappedNext","mappedPrevious"].includes(name)){
            if(!gaming.overlay || !MprisState.hasPlayer)return false
            if(lastMusicStep!==name){
                lastMusicStep=name
                input(({mappedPause:117,mappedResume:117,mappedNext:118,mappedPrevious:120})[name])
                return false
            }
            return Controllers.page==="overlay" && MprisState.isPlaying===(name!=="mappedPause")
        }
        if(name==="musicPanel") {
            inQuickGaming=!gaming.immersive
            if(!MprisState.hasPlayer || !gaming.overlay)return false
            if(gaming.overlay.immersive && GameImages.enabled && GameImages.landscape(gaming.overlay.backdrop) &&
                !gaming.overlay.artReady)return false
            if(gaming.overlay.immersive && gaming.overlay.compact && !gaming.overlay.section) {
                panelPress("music")
                return false
            }
            return (gaming.overlay.immersive || gaming.overlay.solid) && MprisState.trackTitle==="Levitating" && MprisState.isPlaying &&
                gaming.overlay.navigator.targets().some(t=>t.objectName==="quickgaming-play")
        }
        if (["musicPause","musicResume","musicNext","musicPrevious","musicSeek","musicRemove","musicJump","inboxOpen","inboxDismiss","inboxAlert","inboxConfirm","inboxEmpty"].includes(name)) {
            const view=gaming.overlay
            if (!view)return false
            if(name==="musicSeek" && view.wideMusic && view.subview?.showingQueue){input(1);return false}
            if(name==="musicRemove" && view.wideMusic && !view.subview?.showingQueue){input(2);return false}
            if (lastMusicStep!==name) {
                const actions={musicPause:"play",musicResume:"play",musicNext:"next",musicPrevious:"previous",
                    musicRemove:"remove-0",musicJump:"queue-0",inboxOpen:"message-0",inboxDismiss:"dismiss-0",inboxAlert:"alerts",
                    inboxConfirm:"clear",inboxEmpty:"clear"}
                if (name==="musicSeek") {
                    if(!panelPress("position"))return false
                    view.navigate(14)
                    view.navigate(1)
                } else if(name==="musicRemove" && view.wideMusic)input(3)
                else if(!panelPress(actions[name]))return false
                lastMusicStep=name
                return false
            }
            if(name==="musicPause")return !MprisState.isPlaying
            if(name==="musicResume")return MprisState.isPlaying
            if(name==="musicSeek")return MprisState.position>68 && !!view.subview
            if(name==="musicRemove")return view.subview?.tracks.length===7 && view.subview.tracks[0].title==="Midnight City"
            if(name==="musicJump")return view.subview?.tracks.length===6 && MprisState.trackTitle==="Midnight City"
            if(name==="inboxOpen")return !!view.subview?.expanded
            if(name==="inboxDismiss")return NotifService.gameMessages.length===2
            if(name==="inboxAlert")return SettingsPreferences.accessibility.gamingAlerts
            if(name==="inboxConfirm")return view.subview?.clearSnapshot?.length===2
            if(name==="inboxEmpty")return NotifService.trackedCount===0 && !view.subview?.clearSnapshot
            return true
        }
        if(name==="musicForward" || name==="musicRewind") {
            const view=gaming.overlay, queue=view?.subview
            if(!view?.immersive || !queue || queue.pageSize>=queue.tracks.length)return false
            const expected=name==="musicForward" ? 1 : 0
            if(lastMusicStep!==name) {
                lastMusicStep=name
                input(expected?10:9)
                return false
            }
            return queue.pageIndex===expected && view.navigator.current?.objectName==="quickgaming-queue-"+(queue.pageSize*expected)
        }
        if(name==="musicExpand") {
            const view=gaming.overlay
            if(!view?.wideMusic)return !!view?.subview
            if(!view.subview?.showingQueue){input(2);return false}
            return view.navigator.current?.objectName==="quickgaming-queue-0"
        }
        if(name==="musicQueue") {
            if(gaming.overlay?.section!=="music") {panelPress("music");return false}
            return gaming.overlay.subview?.tracks.length===8 && MprisState.positionWatchers>0 &&
                ShelfState.queueData.player===MprisState.activePlayer.dbusName
        }
        if(name==="musicDone") {
            if(gaming.overlay?.section) {gaming.overlay.navigate(1);return false}
            return !Object.keys(ShelfState.queueObservers).some(k=>k.startsWith("quickgaming-")) && MprisState.positionWatchers===0
        }
        if(name.startsWith("mail")) {
            const view=gaming.overlay
            if(!view)return false
            if(view.section!=="inbox") {panelPress("inbox");return false}
            const box=view.subview
            if(!box || !NotifService.readingInGame || NotifService.popupModel.count)return false
            if(name==="mailBatch")return box.messages.length===7 && box.pageIndex===0 &&
                NotifService.unreadCount===7-box.pageSize
            if(name==="mailSelect"){
                mailOrigin=Math.min(2,box.pageSize-1)
                mailTarget=box.messages[mailOrigin]
                return view.navigator.select(view.navigator.targets().find(b=>b.objectName==="quickgaming-message-"+mailOrigin))
            }
            if(name==="mailArrive")return box.messages.length===8 && box.messages[mailOrigin+1]===mailTarget &&
                mailFocus(box,mailOrigin+1,"message")
            if(name==="mailAction"){
                if(!box.expanded){input(0);return false}
                const button=view.navigator.targets().find(b=>b.objectName==="quickgaming-dismiss-"+((mailOrigin+1)%box.pageSize))
                return box.expanded===mailTarget && button && view.navigator.select(button)
            }
            if(name==="mailDuring")return box.messages.length===9 && box.messages[mailOrigin+2]===mailTarget &&
                box.expanded===mailTarget && mailFocus(box,mailOrigin+2,"dismiss")
            if(name==="mailDismiss"){
                if(lastMusicStep!==name){lastMusicStep=name;input(0);return false}
                return box.messages.length===8 && !box.messages.includes(mailTarget) && !box.expanded &&
                    box.messages[0].body==="mailDuring" && box.messages[1].body==="mailArrive" &&
                    mailFocus(box,mailOrigin+2,"message")
            }
            if(name==="mailExit")return !box.clearSnapshot && !box.expanded && box.canDismiss
            if(name==="mailQuiet" || name==="mailLoud") {
                if(lastMusicStep!==name) {
                    if(name==="mailQuiet")initialQuiet=NotifService.dndEnabled
                    lastMusicStep=name
                    input(3)
                    return false
                }
                return NotifService.dndEnabled===(name==="mailQuiet"?!initialQuiet:initialQuiet) && box.canDismiss
            }
            if(name==="mailQuick") {
                if(lastMusicStep!==name) {
                    if(!box.canDismiss || view.navigator.current!==box.selection?.control)return false
                    lastMusicStep=name
                    mailTarget=box.selection.item
                    input(2)
                    return false
                }
                return box.messages.length===7 && !box.messages.includes(mailTarget) &&
                    box.canDismiss && box.messages.includes(box.selection.item)
            }
            if(name==="mailExpand"){
                if(!box.expanded){panelPress("message-"+(box.pageSize-1));return false}
                return box.expanded===box.messages[box.pageSize-1]
            }
            if(name==="mailShift")return box.messages.length===8 && box.pageIndex===1 &&
                box.expanded===box.messages[box.pageSize] && NotifService.unreadCount===1+Math.max(0,8-2*box.pageSize) &&
                view.navigator.current?.objectName==="quickgaming-message-0"
            if(name==="mailNext" || name==="mailBack"){
                if(lastMusicStep!==name) {
                    lastMusicStep=name
                    input(name==="mailNext"?10:9)
                    return false
                }
                return box.pageIndex===(name==="mailNext"?1:0) && !box.expanded &&
                    NotifService.unreadCount===Math.max(0,8-2*box.pageSize) && mailFocus(box,box.pageIndex*box.pageSize,"message")
            }
            if(name==="mailConfirm") {
                if(!box.clearSnapshot){panelPress("clear");return false}
                return box.clearSnapshot.length===8
            }
            if(name==="mailNew")return box.clearSnapshot?.length===8 && box.messages.length===9 && NotifService.unreadCount===1+Math.max(0,8-2*box.pageSize)
            if(name==="mailClear"){
                if(lastMusicStep!==name) {
                    if(!panelPress("clear"))return false
                    lastMusicStep=name
                }
                return !box.clearSnapshot && box.messages.length===1 && !box.pageIndex &&
                    box.messages[0].summary==="Latest notification" && !NotifService.unreadCount &&
                    view.navigator.current?.objectName==="quickgaming-message-0"
            }
        }
        if(name==="inboxPanel") {
            const view=gaming.overlay
            if (!view || NotifService.trackedCount!==3 || NotifService.popupModel.count!==0)return false
            if (view.section!=="inbox") {panelPress("inbox");return false}
            return NotifService.readingInGame && !NotifService.unreadCount && view.subview?.messages.length===3
        }
        if(name.startsWith("feed")){
            const panel=gaming.overlay,c=gaming.community,detail=panel?.subview
            if(!panel || !c.state)return false
            if(panel.section!=="inbox"){panelPress("inbox");return false}
            if(!detail)return false
            if(name==="feedMessage"){
                if(!detail.expanded){panelPress("message-0");return false}
                return detail.expanded.target==="A".repeat(64) && !c.newUpdates && c.unread===1 &&
                    detail.messages.length===1 && !detail.expanded.detail
            }
            if(name==="feedChat"){
                if(!gaming.socialView){panelPress("action-0");return false}
                return !NotifService.readingInGame && gaming.socialView.mode==="chat" &&
                    gaming.socialView.contact?.name==="Maya" && !c.unread && c.state.messages?.length===3
            }
            if(name==="feedReturn"){
                if(gaming.socialView){input(1);return false}
                if(detail.expanded){input(1);return false}
                return NotifService.readingInGame && !c.visible && detail.messages.length===1
            }
            if(name==="feedHide"){
                SettingsPreferences.notifications.previews="never"
                return !detail.preview && !c.detailText(c.updates[0])
            }
            if(name==="feedSnapshot"){
                if(!detail.clearSnapshot){panelPress("clear");return false}
                return detail.clearSnapshot.length===1
            }
            if(name==="feedArrival"){
                if(lastMusicStep!==name){
                    c.post("notice",{kind:"download",title:"New download"})
                    lastMusicStep=name
                }
                return detail.messages.length===2 && c.newUpdates===1 && detail.clearSnapshot?.length===1
            }
            if(name==="feedClear"){
                if(lastMusicStep!==name){
                    if(!panelPress("clear"))return false
                    lastMusicStep=name
                }
                return detail.messages.length===1 && detail.messages[0].kind==="download" && !detail.clearSnapshot && !c.newUpdates
            }
        }
        if(name==="inboxHidden") {
            SettingsPreferences.notifications.previews="never"
            return !gaming.overlay?.subview?.preview
        }
        if(name==="audioList") {
            const view=gaming.overlay
            if(!view?.sink || view.outputs.length!==2)return false
            if(view.section!=="sound"){view.openSection("sound");return false}
            return view.immersive ? view.subview?.rows?.length>=4 : view.navigator.targets().length>=4
        }
        if(name==="audioChanged") {
            const view=gaming.overlay
            if(!view?.sink)return false
            if(sinkChoice<0) {
                sinkChoice=view.outputs.findIndex(n=>n!==view.sink)
                const label=view.outputName(view.outputs[sinkChoice])
                if(view.immersive) {
                    const n=view.subview.rows.findIndex(row=>row.sink===view.outputs[sinkChoice])
                    if(n<0){sinkChoice=-1;return false}
                    view.subview.index=n
                    view.navigate(0)
                    return false
                }
                const item=view.navigator.targets().find(t=>t.text===label)
                if(!item) {sinkChoice=-1;return false}
                view.navigator.select(item)
                view.navigate(0)
                return false
            }
            if(view.sink!==view.outputs[sinkChoice])return false
            if(view.section)view.navigate(1)
            return !view.section
        }
        if(name==="overlayLight") {
            ShellConfig.options.appearance.mode="light"
            return Theme.isLight && !gaming.error
        }
        if(name==="overlayLarge") {
            SettingsPreferences.accessibility.textScale=1.3
            SettingsPreferences.accessibility.increaseContrast=true
            SettingsPreferences.accessibility.reduceTransparency=true
            SettingsPreferences.accessibility.reduceMotion=true
            return gaming.overlay?.solid===true && !gaming.error
        }
        if(name==="sessionStart") {
            if(!sampleWindow) {sampleWindow=true;return false}
            if(!gaming.windows.length)return false
            if(!Controllers.gameId) {
                const browser=gaming.browser
                if(!browser) {Controllers.open("library");return false}
                if(browser.busy || browser.featured.length<2)return false
                gaming.entry=Object.assign({},browser.featured[1],{applications:["org.quickshell"]})
                gaming.openedFromLibrary=true
                gaming.onMessage({launched:true,managed:false,tracking:false})
                gaming.leaveGame("library")
                return false
            }
            const view=gaming.browser
            if(!view || view.busy || !view.sessionVisible || !view.game)return false
            if(view.isRunning(view.game)) {view.navigate(13);return false}
            return view.runningTitle===gaming.entry.name && view.isRunning(view.featured[1]) &&
                !view.isRunning(view.featured[0]) && !view.keyboard && Controllers.overlayBlocked
        }
        if(name==="sessionFiltered") {
            const view=gaming.browser
            if(!view?.game || view.busy)return false
            if(view.home) {view.go(1);view.seeking=true;view.search=view.filtered[0].name;return false}
            return view.sessionVisible && view.runningTitle===gaming.entry?.name &&
                view.filtered.length===1 && !view.isRunning(view.game)
        }
        if(name==="sessionEnded") {
            if(sampleWindow){sampleWindow=false;return false}
            const view=gaming.browser
            return !!view?.game && view.seeking && view.filtered.length===1 &&
                !Controllers.gameId && !view.sessionVisible && !view.runningTitle && !view.runningEntry
        }
        if(name==="gamePanel") {
            if(!gaming.overlay)return false
            if(!Controllers.gameId) {
                gaming.entry={uid:"steam:42",name:"Alpine Echo",applications:["org.quickshell"]}
                gaming.openedFromLibrary=true
                gaming.onMessage({launched:true,managed:false,tracking:false})
                Controllers.open("overlay")
                return false
            }
            if(!Controllers.devices.length)Controllers.backendDevices=saved
            return Controllers.overlayBlocked && !gaming.overlay.navigator.enabled && gaming.activeTitle==="Alpine Echo"
        }
        if(name==="libraryDuringGame") {
            if(gaming.overlay){gaming.overlay.leave("library");return false}
            const view=gaming.browser
            if(!view?.game || view.busy)return false
            const selected=view.game
            input(14)
            return view.playing && view.game===selected && view.sessionVisible && view.runningTitle==="Alpine Echo" &&
                !!view.runningEntry && view.runningEntry.uid==="steam:42" && Controllers.overlayBlocked && Controllers.gameId==="steam:42" &&
                Controllers.route==="direct" && Controllers.remote==="direct"
        }
        if(name==="protectedResume") {
            if(gaming.browser){gaming.browser.resume();return false}
            if(!Controllers.page){Controllers.open("overlay");return false}
            return !!gaming.overlay && gaming.overlay.blocked && Controllers.route==="direct"
        }
        if(name==="gameWindows") {
            if(!gaming.overlay)return false
            if(!secondWindow){secondWindow=true;return false}
            if(gaming.overlay.section!=="windows") gaming.overlay.openSection("windows")
            return gaming.overlay.apps.length===2
        }
        if(name==="closeWindows") {
            if(gaming.overlay?.section)gaming.overlay.back()
            sampleWindow=false
            secondWindow=false
            return !Controllers.gameId && Controllers.page==="library" && !!gaming.browser?.game &&
                !gaming.browser.playing && !gaming.browser.sessionVisible && !gaming.browser.runningTitle &&
                !gaming.browser.runningEntry && Controllers.remote==="navigate"
        }
        if(name.startsWith("wizard")) {
            const panel=gaming.padPanel
            const wizard=panel?.assistant
            if(name==="wizardStart") {
                Controllers.open("controllers")
                if(!wizard || !Controllers.pad || Controllers.remote!=="test")return false
                if(panel.section!=="setup") {panel.select(Controllers.deviceId);panel.open("setup")}
                return wizard.needsMapping && wizard.step===0
            }
            if(!wizard)return false
            if(name==="wizardLayout") {
                if(wizard.step===0) {wizard.advance();wizard.layoutIndex=4}
                return wizard.step===1
            }
            if(name==="wizardKeys") {
                if(wizard.step===1) wizard.advance()
                return wizard.nextButton===0 && wizard.step===2
            }
            if(name==="wizardPair") {
                if(wizard.mapping.a!=="b0" || wizard.mapping.b!=="b1") return false
                wizard.nextButton=4
                return true
            }
            if(name==="wizardHat")return wizard.mapping.dpup==="h0.1"
            if(name==="wizardReview") {
                for(let i=0;i<7 && wizard.step<8;i++)wizard.advance()
                return wizard.step===8 && !wizard.missingPair
            }
            if(name==="wizardTry" || name==="wizardRetry") {
                if(!wizard.submitting)wizard.advance()
                return Controllers.preview && Controllers.pad?.family==="Xbox" && wizard.submitting
            }
            if(name==="wizardCancel")return wizard.step===8 && !wizard.submitting && !Controllers.preview && !Controllers.pad.mapped && Controllers.pad.family==="Wheel"
            if(name==="wizardSave")return panel.section==="device" && Controllers.pad?.manualMapping?.dpup==="h0.1" &&
                Controllers.pad.family==="Xbox" && Controllers.pad.hardware==="Wheel" && !Controllers.preview
            return false
        }
        if(name.startsWith("raw")) {
            const panel=gaming.padPanel
            const editor=panel?.editor
            if(name==="rawStart") {
                Controllers.open("controllers")
                if(panel && Controllers.pad && panel.section==="overview"){panel.select(Controllers.deviceId);panel.open("test")}
                return panel?.section==="test" && Controllers.pad?.rawAxes===6 &&
                    Controllers.pad?.mapped===false && Controllers.calibratedAxes.length===6
            }
            if(!editor || Controllers.remote!=="test")return false
            if(name==="rawListen") {
                panel.open("buttons")
                if(!editor.listening) editor.listen()
                return editor.listening
            }
            const capture=({rawA:["a","b0",1],rawB:["b","b1",11],rawHat:["dpup","h0.1",12],rawAxis:["dpdown","+a1",-1]})[name]
            if(capture) {
                if(editor.pending[capture[0]]!==capture[1] || panel.section!=="buttons") return false
                if(capture[2]>=0) {
                    editor.mappingIndex=capture[2]
                    editor.listen()
                }
                return true
            }
            if(name==="rawTrial") {
                if(!Controllers.preview) {Controllers.device({mapping:editor.pending});return false}
                return Controllers.pad?.mappingSource==="Custom" && !Controllers.status.originalButtons
            }
            if(name==="rawUndo") {
                return !Controllers.preview && Controllers.pad?.mappingSource==="Custom" && !editor.modified
            }
            if(name==="rawReset") {
                if(!Controllers.preview) {Controllers.device({mapping:{}});return false}
                return !Controllers.pad.mapped && Controllers.status.originalButtons
            }
            if(name==="rawBack")return panel.section==="buttons" && !Controllers.preview && Controllers.pad.mapped
            return false
        }
        if(["art","artHeld","artExtra","artExtraHeld"].includes(name)) {
            extraArt=name.includes("Extra")
            showArt=true
            animateArt=name.endsWith("Held")
            Controllers.axes=animateArt?[.68,-.24,.22,.42,.66,.92]:[]
            Controllers.touch=animateArt?[{pad:0,x:.5,y:.42,pressure:.75},{pad:1,x:.25,y:.82,pressure:.2}]:[]
            Controllers.pressed=animateArt?({0:true,7:true,14:true,18:true}):({})
            return Controllers.layouts.length===27
        }
        if(name==="isle") {
            if(!isle.active) {
                isle.active=true
            }
            return !!isle.item && Services.IslandConfig.on("peri") && !Services.IslandConfig.s("autoWide")
        }
        if(name.startsWith("banner")) {
            if(!isle.item || !Controllers.backendDevices.length)return false
            const product=Object.assign({},Controllers.backendDevices[0],{name:name==="banner360"?"Xbox 360 Wireless Controller":"DualSense",
                family:name==="banner360"?"Xbox":"PlayStation",layout:name==="banner360"?"xbox360":"dualsense",player:1,
                connection:name==="banner360"?"Wireless receiver":"Bluetooth",battery:name==="banner360"?-1:name==="bannerCharge"?67:84,
                charging:name==="bannerCharge",mapped:true})
            Controllers.testRegistry=({pads:[product],accessories:[product]})
            isle.item.controllerEvents.present(product,I18n.tr(product.charging?"Charging":"Connected"),product.charging?"charging":"added",false)
            return !!isle.item.controllerEvent && isle.item.controllerEvent.value===(product.battery<0?"":product.battery+"%")
        }
        if(name==="compactPad") {
            return isle.item?.controllerEvent?.event==="added" && padEvents===1 &&
                Controllers.devices.length===1 && !check("island")
        }
        if(name==="expandPad") {
            if(!check("island")) {
                if(isle.item?.controllerEvent && !lastEventAt) {
                    lastEventAt=1
                    Controllers.revealIsland()
                }
                return false
            }
            Controllers.activeScope.restore()
            return Controllers.activeScope.navigator.targets().length>0
        }
        if(name==="collapsePad") {
            if(check("island")) {input(1);return false}
            return !isle.item?.hoverHold && !check("island")
        }
        if(name==="padPower") {
            if(!Controllers.pad)return false
            const d=Controllers.pad
            Controllers.backendDevices=[Object.assign({},d,{battery:55})]
            Controllers.backendDevices=[Object.assign({},d,{battery:11})]
            return isle.item?.controllerEvent?.event==="low"
        }
        if(name==="padCharge") {
            const d=Controllers.pad
            Controllers.backendDevices=[Object.assign({},d,{charging:true,battery:60})]
            return isle.item?.controllerEvent?.event==="charging"
        }
        if(name==="padFull") {
            const d=Controllers.pad
            Controllers.backendDevices=[Object.assign({},d,{charging:false,full:true,battery:100})]
            return isle.item?.controllerEvent?.event==="charged"
        }
        if(name==="priority") {
            const hub=isle.item
            if(!hub)return false
            hub.callState="live"
            hub.dismiss()
            const n=padEvents
            Controllers.notification("Pad","Low",10)
            const filtered=n===padEvents && !hub.controllerEvent
            hub.callState=""
            return filtered
        }
        if(name==="dashboard") {
            if(!check("dashboard")) {
                if(lastEventAt!==2){lastEventAt=2;Controllers.revealIsland()}
                return false
            }
            return Controllers.activeScope.navigator.targets().length>1
        }
        if(name==="pairedPad" || name==="removedPad" || name==="reconnectedPad" || name==="lateRadio" || name==="quietPad") {
            const events=isle.item?.controllerEvents
            if (!events || !events.primed) return false
            const stage=["pairedPad","removedPad","reconnectedPad","lateRadio","quietPad"].indexOf(name)+1
            if(stage!==eventStage) {
                eventStage=stage
                eventStart=Date.now()
                const list=connected=>[{name:"Test Controller",battery:82,connected:connected,paired:connected || stage>1,gamepad:true,link:"virtualLink"}]
                if(stage===1) {
                    events.observeBluetooth(list(false),Controllers.prefix)
                    events.observeBluetooth(list(true),Controllers.prefix)
                    Controllers.backendDevices=[samplePad]
                    Controllers.accessory(samplePad,true)
                } else if(stage===2) {
                    Controllers.backendDevices=[]
                    Controllers.accessory(samplePad,false)
                    events.observeBluetooth(list(false),Controllers.prefix)
                } else if(stage===3) {
                    Controllers.backendDevices=[samplePad]
                    Controllers.accessory(samplePad,true)
                } else if(stage===4) events.observeBluetooth(list(true),Controllers.prefix)
                else {
                    Controllers.gameId="fixture"
                    events.present(samplePad,"Game","profile",false)
                }
                return false
            }
            if(Date.now()-eventStart<1150 || events.changes.length) return false
            if(stage===5) Controllers.gameId=""
            return shell.padEvents===Math.min(3,stage) && shell.btEvents===0 &&
                isle.item?.controllerEvent?.event===(stage===1?"paired":stage===2?"removed":"reconnected")
        }
        if(name==="emptyPower") {
            showAccessories=true
            return Controllers.accessories.length===0
        }
        if(name==="battery") {
            showAccessories=true
            Controllers.backendDevices=[
                {id:40,name:"DualSense",player:1,profile:"",family:"PlayStation",rumble:true,vibration:60,connection:"USB",battery:70,charging:true},
                {id:41,name:"Xbox Wireless",player:2,profile:"",family:"Xbox",connection:"Bluetooth",battery:13},
            ]
            Controllers.testRegistry=({pads:Controllers.devices.slice(),accessories: Controllers.devices.concat([
                {name:"AirPods Pro",connection:"Bluetooth",battery:80,icon:"devices/airpods-pro.svg"},
                {name:"Magic Mouse",connection:"Bluetooth",battery:-1,icon:"devices/mouse.svg"},
                {name:"Magic Keyboard",connection:"USB",battery:99,icon:"devices/keyboard.svg"},
                {name:"Phone",connection:"Bluetooth",battery:43,icon:"devices/smartphone.svg"}
            ])})
            return Controllers.accessories.length===6
        }
        if(name==="shortcuts") {
            desktop=false
            Controllers.leaveDesktop()
            return Controllers.pad?.origin==="SDL Virtual" && Controllers.remote==="shortcuts"
        }
        if(name==="guide")return guideSeen && Controllers.page==="overlay" && !!gaming.overlay
        if(name==="launchpad"){
            if(Controllers.page==="overlay"){input(1);return false}
            if(Controllers.quickMenu){input(1);return false}
            if(!showSearch){showSearch=true;return false}
            if(!spotlightOpened){Controllers.destination("launchpad");return false}
            if(!check("spotlight"))return false
            input(14)
            return true
        }
        if(name==="finishedSearch") {
            if(spotlightOpened){input(1);return false}
            showSearch=false
            return Controllers.remote==="shortcuts"
        }
        if(name==="library"){Controllers.open("library");return !!gaming.browser && !gaming.startingConsole && !gaming.browser.busy}
        if(name==="timingPad")return Controllers.devices.length===1
        if(name==="measure") {
            if(!gaming.browser?.Window.window || gaming.browser.game?.uid!=="manual:0" || Controllers.remote!=="navigate") return false
            measuring=true
            return true
        }
        if(name==="righttab")return gaming.browser?.tab===1
        if(/^showGame[0-9]+$/.test(name)) {
            const app=gaming.browser
            if(!app?.home || !app.game || app.busy)return false
            const target=Number(name.slice(8))
            const present=app.featured.findIndex(g=>g.uid===app.game.uid)
            if(present===target)return true
            input(present<target?14:13)
            return false
        }
        if(name==="homeCommands") {
            const app=gaming.browser
            return app?.home && app.game && app.prompts.width>0 && app.prompts.split>app.prompts.width*.025
        }
        if(name==="unicodeKeys") {
            const k=gaming.browser?.virtualKeys
            if(!k)return false
            const value="A"+"a\u0301"+"👩🏾‍💻"+"🇧🇷"
            k.field.text=value
            k.field.cursorPosition=value.length
            k.navigate(7)
            if(k.field.cursorPosition!==value.length-4)return false
            k.navigate(2)
            if(k.field.text!=="Aa\u0301🇧🇷")return false
            k.navigate(2)
            if(k.field.text!=="A🇧🇷")return false
            k.navigate(8)
            k.navigate(2)
            if(k.field.text!=="A")return false
            k.field.select(0,1)
            k.typeKey("Ç")
            if(k.field.text!=="Ç")return false
            k.field.text="A"
            return true
        }
        if(name==="keyLocale") {
            const k=gaming.browser?.virtualKeys
            if(!k)return false
            const from=k.language
            k.navigate(9)
            k.navigate(9)
            k.navigate(10)
            k.navigate(10)
            if(k.language!==from)return false
            k.navigate(4)
            k.navigate(0)
            k.navigate(4)
            k.navigate(3)
            k.navigate(0)
            return k.field.text==="A1a"
        }
        if(name==="keyFinish") {
            gaming.browser?.virtualKeys?.navigate(6)
            return !gaming.browser?.keyboard && !gaming.browser?.virtualKeys
        }
        if(name==="gamekeys")return gaming.browser?.keyboard && gaming.browser.search==="A"
        if(name==="swindows"){
            if(Controllers.page)Controllers.open("")
            sampleWindow=true
            secondWindow=true
            showSwitch=true
            return ToplevelManager.toplevels.values.length>=2
        }
        if(name==="switcher" || name==="windows") {
            if(!check("switcher")) { Controllers.showSwitcher(name==="windows");return false }
            const view=switcherView.item
            if(!view || !view.fromController || view.individual!==(name==="windows"))return false
            const apps=view.apps
            if(name==="windows" ? apps.length<2 : new Set(apps.map(app=>app.cls)).size!==apps.length)return false
            const before=view.index
            input(14)
            return view.index===(before+1)%apps.length && Controllers.activeScope?.area==="switcher"
        }
        if(name==="cancelSwitch"){
            if(check("switcher")) {input(1);return false}
            return true
        }
        if(name==="exitWindows") {
            if(check("switcher")) {input(1);return false}
            sampleWindow=false
            secondWindow=false
            showSwitch=false
            return Controllers.remote==="shortcuts"
        }
        if(name==="settings"){desktop=false;Controllers.leaveDesktop();return Controllers.remote==="shortcuts"}
        if(name==="radial") { if(!Controllers.quickMenu) Controllers.systemAction(109);return Controllers.quickMenu==="radial" }
        if(name==="list") { if(Controllers.quickMenu!=="list") Controllers.systemAction(111);return Controllers.quickMenu==="list" }
        if(name==="desktop") {
            Controllers.quickMenu=""
            desktop=true
            if(!check("desktop")) return false
            if(Controllers.activeScope.navigator.current!==source)Controllers.activeScope.navigator.select(source)
            if(!count)input(0)
            return count===1
        }
        if(name==="cursor") {
            if(!check("desktop")) return false
            Controllers.cursor(5,2)
            if(count===1)input(0)
            return count===2
        }
        if(name==="edit") {
            if(!check("desktop"))return false
            if(!desktopNavigation.field) {input(12);input(0);return false}
            if(!entry.text) input(0)
            return entry.text==="A"
        }
        if(name==="edited") {
            if(desktopNavigation.field) {input(3);input(14);input(0);input(1)}
            return !desktopNavigation.field && entry.text==="As"
        }
        if(name==="widget") {
            if(!widgetMenu.visible) {
                saved=desktopNavigation.navigator.current
                widgetMenu.openAt(160,160,[{label:"Choice",action:"one"},{label:"Group",children:[{label:"Inner",action:"two"}]}])
            }
            return check("widgetMenu") && Controllers.activeScope.navigator.targets().length===2
        }
        if(name==="child") {
            if(check("widgetMenu")) {
                Controllers.activeScope.navigator.select(Controllers.activeScope.navigator.targets()[1])
                input(0)
                return false
            }
            return check("widgetSubmenu") && Controllers.activeScope.navigator.targets().length===1
        }
        if(name==="restored") {
            if(check("widgetSubmenu")) {input(1);return false}
            if(check("widgetMenu")) {input(1);return false}
            return check("desktop") && saved===Controllers.activeScope.navigator.current && Controllers.activeScope.navigator.engaged
        }
        if(name==="power") {power=true;return check("power") && Controllers.activeScope.navigator.targets().length===2}
        if(name==="center") {
            if(power) {input(1);return false}
            ccOpened=true
            if(!check("controlCenter") || Controllers.activeScope.navigator.targets().length<3) return false
            if(!Controllers.activeScope.navigator.engaged) Controllers.activeScope.restore()
            return Controllers.activeScope.navigator.engaged
        }
        if(name==="ccTile") {
            showAccessories=false
            ControlCatalog.add("controllersWidget")
            ccOpened=true
            if(!check("controlCenter")) return false
            const nav=Controllers.activeScope.navigator
            const tile=nav.targets().find(item=>item.objectName==="controller-tile")
            return !!tile && nav.select(tile)
        }
        if(name==="ccExpanded") {
            if(check("controlCenter")) {input(0);return false}
            if(!check("controllerPanel") || Controllers.activeScope.navigator.targets().length<5)return false
            Controllers.activeScope.restore()
            return cc.controllerExpanded
        }
        if(name==="ccRestored") {
            if(check("controllerPanel")) { input(1);return false }
            return check("controlCenter") && !cc.controllerExpanded &&
                Controllers.activeScope.navigator.current?.objectName==="controller-tile"
        }
        if(name==="controls") {
            if(check("controlCenter")) {input(6);return false}
            return check("controlGallery") && Controllers.activeScope.navigator.targets().length>=3
        }
        if(name==="system") {
            if(ControlCatalog.galleryOpen || ccOpened) {input(1);return false}
            appleMenuOpened=true
            if(!check("system") || Controllers.activeScope.navigator.targets().length<4) return false
            Controllers.activeScope.restore()
            return !!Controllers.activeScope.navigator.current
        }
        if(name==="notifications") {
            if(appleMenuOpened) {input(1);return false}
            notifCenterOpened=true
            if(!check("notifications") || !Controllers.activeScope.navigator.targets().length) return false
            Controllers.activeScope.restore()
            return !!Controllers.activeScope.navigator.current
        }
        if(name==="popover") {
            if(notifCenterOpened) {input(1);return false}
            popover=true
            if(!check("popover") || !Controllers.activeScope.navigator.targets().length) return false
            Controllers.activeScope.restore()
            return !!Controllers.activeScope.navigator.current
        }
        if(name==="widgets") {
            if(popover) {input(1);return false}
            WidgetState.openGallery("desktop")
            if(!check("widgetsGallery") || Controllers.activeScope.navigator.targets().length<2) return false
            Controllers.activeScope.restore()
            return !!Controllers.activeScope.navigator.current
        }
        if(name==="titles") {
            if(WidgetState.galleryZone) {input(1);return false}
            Controllers.desktopArea="menus"
            if(!check("menus") || !Controllers.activeScope.navigator.targets().length) return false
            Controllers.activeScope.restore()
            return !!Controllers.activeScope.navigator.current
        }
        if(name==="application") {
            if(check("menus")) {input(0);return false}
            if(!check("menu"))return false
            input(12)
            return true
        }
        if(name==="dock") {
            if(check("menu")){input(1);return false}
            showDock=true
            Controllers.desktopArea="dock"
            if(!check("dock") || !Controllers.activeScope.navigator.targets().length)return false
            Controllers.activeScope.restore()
            return !!Controllers.activeScope.navigator.current
        }
        if(name==="dockmenu") {
            if(check("dock")){input(2);return false}
            return check("dockMenu") && Controllers.activeScope.navigator.targets().length>0
        }
        if(name==="spotlight") {
            if(check("dockMenu")){input(1);return false}
            if(!showSearch){showSearch=true;return false}
            if(!spotlightOpened){Controllers.systemAction(106);return false}
            if(!check("spotlight"))return false
            if(!Controllers.activeScope.field){input(3);return false}
            if(!Controllers.activeScope.field.text)input(0)
            return Controllers.activeScope.field.text==="A"
        }
        if(name==="done") {
            Controllers.leaveDesktop()
            gaming.locked=true
            return Controllers.route==="suspended" && !Controllers.page
        }
        return false
    }
    IpcHandler {
        target:"probe"
        function open(page:string):string {
            const ok=shell.perform(page)
            if(!ok && page.startsWith("keyNav")) {
                const b=gaming.browser
                return JSON.stringify([keyStep,Controllers.method,b?.activeFocus,b?.tab,b?.tool,b?.keyboard,b?.seeking,
                    keyStart,b?.game?.uid,b?.featured.length,b?.settled,b?.shelf,b?.favorites.length,b?.covered,b?.Window.window?.activeFocusItem?.toString(),
                    gaming.shop?.activeFocus,gaming.socialView?.activeFocus,b?.preferences?.menu?.selected?.id,
                    gaming.confirmingExit,gaming.presentationExit?.selected?.id])
            }
            if(!ok && page.startsWith("stream"))return JSON.stringify({page:Controllers.page,
                route:Controllers.route,remote:Controllers.remote,guide:Controllers.status.guide,
                blocked:Controllers.overlayBlocked,focus:gaming.overlay?.activeFocus,menu:Controllers.streamMenu,
                channel:!!gaming.entry?.inputChannel,video:gaming.streamReady,record:gaming.awaitingWindow,current:gaming.entry?.uid,launching:gaming.starting,
                active:gaming.appId,handle:gaming.gameHandle?.appId,visible:gaming.gameVisible,
                selected:gaming.overlay?.selected,pick:gaming.browser?.cloud?.selected?.id,reason:gaming.launchError?.cloudError})
            if(!ok && page==="quickGuide")return JSON.stringify({page:Controllers.page,active:gaming.active,entering:gaming.entering,
                prepared:gaming.session.prepared,starting:gaming.startingConsole,immersive:gaming.immersive,wanted:gaming.session.wanted,
                attaching:gaming.attaching,busy:gaming.running.busy,browser:!!gaming.browser,catalog:gaming.browser?.busy,
                settled:gaming.browser?.settled,screen:gaming.monitor})
            if(!ok && page.startsWith("preset")){
                const p=gaming.padPanel,v=p?.studio?.presets
                return JSON.stringify([p?.section,v?.level,v?.selected?.id,v?.ready,v?.pending,v?.field,v?.editor?.field.text,
                    v?.entries?.length,v?.chosen?.name,v?.form?.loaded,v?.form?.assigned,v?.games?.length,
                    v?.controls?.transferring,p?.fileAction,p?.message,Controllers.lastFailure])
            }
            if(!ok && page.startsWith("calibrate")){
                const c=gaming.padPanel?.tester,t=c?.travel
                return JSON.stringify([c?.step,c?.visible,c?.canAdvance,t?.resting,t?.running,t?.values,t?.axes,t?.samples,t?.measured,axisAction])
            }
            if(!ok && page.startsWith("steer")){
                const p=gaming.padPanel,v=p?.studio?.navigation
                return JSON.stringify([p?.section,v?.level,v?.selected?.id,v?.writable,v?.typing,!!Controllers.preview,Controllers.lastFailure,axisAction])
            }
            if(!ok && page.startsWith("diag")){
                const p=gaming.padPanel,v=p?.studio?.diagnosis
                return JSON.stringify([p?.section,v?.level,v?.selected?.id,v?.connected,v?.backend?.section,
                    v?.backend?.recordingFor,Controllers.history.length,Controllers.logging,p?.fileAction])
            }
            if(!ok && page.startsWith("sensor")){
                const p=gaming.padPanel,v=p?.studio?.hardware
                return JSON.stringify([p?.section,v?.level,v?.selected?.id,v?.available,v?.reading,v?.sensor,
                    p?.controls?.readingId,p?.controls?.sampling,p?.controls?.samples?.length,
                    v?.calibrationResult,v?.motion?.bias,v?.motion?.mode,Controllers.gyro,Controllers.lastFailure])
            }
            if(!ok && page.startsWith("axis")){
                const v=gaming.padPanel?.studio?.tuning
                return JSON.stringify({page:v?.level,at:v?.selected?.id,step:axisAction,current:v?.reading,
                    axes:Controllers.axes,hi:v?.positive,lo:v?.negative,pulses:[pulseReplies,stopReplies],
                    ready:v?.activePad,drive:Controllers.panelAxes,err:Controllers.lastFailure})
            }
            if(!ok && page.startsWith("padUi") && gaming.padPanel?.studio?.modal){const ui=gaming.padPanel.studio;return JSON.stringify({page:ui.page,code:ui.modal.selected?.code,action:ui.dialog.actions,index:ui.modal.index})}
            if(ok) return page
            const current=Controllers.activeScope
            if(page.startsWith("quickSearch"))return JSON.stringify({connected:Controllers.connected,enabled:Controllers.enabled,locked:Controllers.locked,preferences:SettingsPreferences.ready,locale:I18n.ready,requested:shell.showSearch,opened:shell.spotlightOpened,step:keyStep,
                hasFocus:current?.scope && shell.findField(current.scope)?.activeFocus,
                typed:current?.scope && shell.findField(current.scope)?.text.length,area:current?.area,owner:current?.owner,route:Controllers.route,remote:Controllers.remote,apps:DesktopEntries.applications.values.filter(a=>a.name==="QuickGaming").length})
            const padNav=gaming.padPanel?.navigator
            return JSON.stringify({card:[cardMove,gaming.runningView?.cardPhase,gaming.runningView?.clockMs,!!retainedCard,gaming.runningView?.previousMode],prefs:[gaming.browser?.preferences?.section,gaming.browser?.preferences?.menu?.selected?.id,gaming.browser?.preferences?.menu?.activeFocus,gaming.browser?.preferences?.subview?.mode,gaming.browser?.preferences?.subview?.selected?.id],focus:[Controllers.panelAxes,Controllers.axisHeld,padNav?.lastDirection,padNav?.targets().indexOf(padNav.current),padNav?.current?.label,padNav?.targets().map(n=>n.label||n.text||n.kind||String(n))],social:[gaming.community.page,gaming.community.error,!!gaming.community.state,gaming.socialView?.sheet?.selected?.id,gaming.socialView?.sheet?.rows?.length,Controllers.typing,gaming.community.state?.profiles?.length,Controllers.busy,gaming.community.prepared,gaming.community.pendingDetail,gaming.community.closing,gaming.community.games.length,gaming.community.progress?.focus?.seconds,gaming.community.serviceReady,gaming.community.operation,gaming.community.progress?.backups?.length,gaming.community.busy,gaming.community.modifying,gaming.community.requestOwner===gaming.community.person.id],mix:[gaming.musicHub?.queue?.provider,gaming.musicHub?.queue?.items?.length,gaming.musicHub?.watching,ShelfState.ready,gaming.audio.page,gaming.audio.error,gaming.musicHub?.sheet?.selected?.id,gaming.audio.state?.status,gaming.musicHub?.collection?.items?.length,MprisState.trackTitle,gaming.musicHub?.now?.lines?.length,gaming.audio.request?.view,gaming.audio.operation,gaming.audio.busy,gaming.musicHub?.pending],shop:[gaming.commerce.page,gaming.commerce.error,gaming.shop?.sheet.index,gaming.shop?.transfers?.moving,gaming.shop?.transfers?.tracking,gaming.shop?.transfers?.job?.stage,gaming.commerce.jobs.map(j=>[j.stage,j.priority,j.done,j.id===gaming.shop?.transfers?.movingId])],live:gaming.appId,clips:[gaming.capture.galleryError,gaming.capture.galleryTask,gaming.capture.browsing,gaming.clipsView?.shelf?.section,gaming.clipsView?.shelf?.clip?.seconds,gaming.clipsView?.shelf?.options?.selected?.id,gaming.clipsView?.shelf?.trimming?.begin,gaming.clipsView?.shelf?.trimming?.finish],cap:[gaming.capture.error,gaming.capture.live,gaming.capture.pending,gaming.capture.capturing,gaming.capture.record,gaming.capture.buffered,gaming.capture.recorded,gaming.capture.seconds,gaming.capture.clips.length,gaming.statusTitle,gaming.overlay?.subview?.mode],session:gaming.running.page,handle:gaming.gameHandle?.appId,total:gaming.running.games.length,selectedGame:gaming.runningView?.selected?.id,visible:gaming.gameVisible,transaction:gaming.running.transaction?.action,guide:Controllers.guideShortcut,request:Controllers.status.guide,nav:Controllers.desktop,music:gaming.overlay?.section,paused:!MprisState.isPlaying,track:MprisState.trackTitle,sec:MprisState.position,
                watchers:MprisState.positionWatchers,overlayKeys:[gaming.overlay?.activeFocus,gaming.overlay?.actions?.[gaming.overlay.selected]?.key,gaming.overlay?.navigator.targets().find(t=>t.activeFocus)?.objectName,Controllers.method,lastMusicStep],queue:gaming.overlay?.subview?.tracks?.length,messages:NotifService.trackedCount,mail:inboxState(),area:current?.area, owner:current?.owner,targets:current?.navigator.targets().length,
                uid:gaming.browser?.game?.uid,filter:gaming.browser?.filter,editor:[gaming.browser?.editor?.page,gaming.browser?.editor?.section,gaming.browser?.editor?.sheet.selected?.id,gaming.browser?.editor?.hasChanges,gaming.browser?.editor?.failed,gaming.browser?.browsingApps],field:gaming.browser?.editor?.typing?.text,waiting:gaming.starting,gameId:Controllers.gameId,events:shell.padEvents,radio:shell.btEvents,pads:Controllers.devices.length,kind:isle.item?.kind,event:isle.item?.controllerEvent?.event,route:Controllers.route,backend:Controllers.remote,items:Controllers.surfaces.map(s=>s?.area),
                wizard:gaming.padPanel?.assistant.step,submitting:gaming.padPanel?.assistant.submitting,
                tab:gaming.padPanel?.profiles.tab,ready:gaming.padPanel?.profiles.ready,loaded:gaming.padPanel?.profiles.loaded,profile:gaming.padPanel?.profiles.chosen,draft:gaming.padPanel?.profiles.draft,page:gaming.padPanel?.section,preview:Controllers.preview,mine:Controllers.status.mine,
                state:Controllers.status.type,context:Controllers.status.context,layout:Controllers.pad?.layout,
                mapping:Controllers.pad?.manualMapping,text:entry.text,count:shell.count})
        }
    }
}
