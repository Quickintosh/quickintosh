pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.services
import qs.ui.topbar.statusarea.notifcenter

Scope {
    id: root
    required property bool active
    required property bool locked
    readonly property var padPanel: presentation.item?.padPanel || null
    property var savedView: ({})
    property var entry: null
    readonly property alias session: sessionState
    readonly property bool immersive: sessionState.active
    readonly property bool isolated: sessionState.protectedView
    // A delayed window is normal, especially during a cold Steam/Proton start.
    // Only present recovery actions when the user can actually resolve a problem.
    readonly property bool choosing: isolated && !runningState.busy && !attaching && !!Controllers.gameId &&
        !gameVisible && !starting && !closing.running && !Controllers.page &&
        (waitExpired || (offerWindows && sessionState.choices.length>0))
    GameActivation { id:activation; coordinator:root }
    GameStreamFocus {
        id:streamFocus
        host:root
        focused:!!presentation.item?.ownsFocus
    }
    readonly property bool streamReady:streamFocus.video
    readonly property var streamMeasurements:streamFocus.measurements
    onStreamReadyChanged:if(streamReady)Qt.callLater(recordOpening)
    readonly property bool attaching:activation.busy
    property string statusTitle:""
    property string statusDetail:""
    property string statusIcon:""
    property string statusScreen:""
    readonly property bool statusVisible:statusLifetime.running
    property string statusPreview:""
    property bool statusAlert:false
    function showStatus(title,detail="",icon="",screen="",preview="",alert=false) {
        if (!active || locked || Controllers.locked || Controllers.page) return
        dismissStatus.stop()
        statusScreen=screen || monitor || Hyprland.focusedMonitor?.name || ""
        statusAlert=alert
        statusPreview=preview
        statusTitle=title
        statusDetail=detail
        statusIcon=icon
        statusLifetime.restart()
    }
    function openInbox() {
        if(!overlay)Controllers.open("overlay","inbox")
        Qt.callLater(()=>{if(Controllers.page==="overlay")overlay?.openSection("inbox")})
    }
    function clearStatus() {
        statusLifetime.stop()
        dismissStatus.stop()
        statusAlert=false
        statusPreview=""
        statusTitle=""
        statusDetail=""
        statusIcon=""
    }
    Timer {
        id:statusLifetime
        interval:root.statusAlert ? SettingsPreferences.accessibility.gamingNoticeDuration:2700
        onTriggered:dismissStatus.restart()
    }
    Timer {id:dismissStatus;interval:GameMotion.duration(260);onTriggered:root.clearStatus()}
    LazyLoader {
        active:root.active && !root.locked && !Controllers.locked && !!root.statusTitle
        GameStatusNotice {coordinator:root}
    }
    GameCommunity {id:socialSession;host:root}
    readonly property alias community:socialSession
    readonly property var socialView:presentation.item?.socialView || null
    readonly property var clipsView:presentation.item?.clipsView || null
    GameAudio {id:audioSession;host:root}
    readonly property alias audio:audioSession
    readonly property var musicHub:presentation.item?.musicHub || null
    GameCommerce {
        id:market
        host:root
        onLibraryChanged:uid=>{
            if(root.browser) {
                root.browser.restore=uid
                root.browser.run("list")
            }
        }
    }
    readonly property alias commerce:market
    readonly property var shop:presentation.item?.shop || null
    GameCapture { id:recorder; host:root }
    readonly property alias capture:recorder
    GameRunning {
        id:runningState
        host:root
        onPlay:(item,direct,position)=>root.startGame(item,direct,position)
        onWindowGone:uid=>socialSession.windowGone(uid)
    }
    readonly property alias running:runningState
    readonly property var runningView:presentation.item?.runningView || null
    property bool leaving: false
    property bool entering: false
    property bool confirmingExit: false
    readonly property bool startingConsole: entering && library && active && !locked && !Controllers.locked
    function requestExit() {
        if(locked || !active || starting || Controllers.locked) return
        if(entering) {leaveGame("");return}
        confirmingExit=true
    }
    function cancelExit() {
        confirmingExit=false
        if(library) browser?.forceActiveFocus()
        else overlay?.restoreFocus()
    }
    GameSession {
        id: sessionState
        onRegistered: token=>{
            const allowed=root.starting && !!root.entry && root.active && !root.locked && !Controllers.locked && root.library &&
                (isolatedTest || (root.isolated && /^[a-f0-9]{32}$/.test(token)))
            const grant={launch:allowed,token:token}
            if(allowed && root.entry?.streamKey) {
                const prefs=SettingsPreferences.accessibility
                const device=Controllers.driver || Controllers.pad
                const back=Controllers.method==="keyboard" || Controllers.promptStyle==="keyboard" || !device ?
                    "Esc":Controllers.promptName(1,device)
                grant.presentation={language:I18n.lang,back:back,opening:prefs.gamingOpening,
                    backdrop:GameImages.enabled,logo:prefs.gamingLogo && !prefs.increaseContrast,
                    simple:prefs.increaseContrast || prefs.reduceTransparency,safe:GamePresentation.fraction,
                    textScale:prefs.textScale,motion:GameMotion.scale}
            }
            play.control(grant)
            if(!allowed)root.error=true
        }
        onEnded: {
            root.suppressReturn=true
            root.error=true
            root.leaveGame("")
        }
        onStoppingChanged: if(!stopping)Qt.callLater(root.flushLauncher)
        onChoiceFailed:root.error=true
        onShownChanged:root.handoff()
    }
    function syncSession() {
        if(!active || leaving) {libraryArt=null;sessionState.leave();return}
        if(attaching || runningState.busy || (sessionState.active && runningState.others.length))return
        if(library && !locked && !sessionState.wanted) {
            const target=Quickshell.screens.find(s=>s.name===root.monitor)?.name || Hyprland.focusedMonitor?.name
            entering=true
            sessionState.enter(target)
        } else if(!Controllers.page && !entry && !opening && !starting) sessionState.leave()
    }
    Component.onCompleted: {
        Qt.callLater(syncSession)
        Quickshell.execDetached(["@python@",Quickshell.shellDir+"/tahoedock/game_tv.py","restore"])
    }
    onLibraryChanged: {
        if(library) {
            leaving=false
            if(active && !locked && !sessionState.wanted)entering=true
        } else entering=false
        Qt.callLater(syncSession)
    }
    onOpeningChanged: if(!opening)Qt.callLater(syncSession)
    onEntryChanged: if(!entry)Qt.callLater(syncSession)
    property bool detaching:false
    function detachWorker() {
        if (play.running) {
            detaching=true
            play.control({detach:true})
        } else Qt.callLater(runningState.commit)
    }
    function restoreGame(record) {
        savedView=record.view || ({})
        attachGame({handle:record.handle,item:record.item,pid:record.pid,name:record.item.name,screen:monitor},false)
    }
    function clearForeground() {
        closing.stop()
        waitingForWindow.stop()
        handoffLimit.stop()
        steamStart=0
        matchingWindow=false
        waitExpired=false
        awaitingWindow=""
        tracking=false
        attachedHandle=null
        childPid=0
        Controllers.exclusive=false
        Controllers.managed=false
        Controllers.gameProfile=""
        Controllers.gameId=""
        Controllers.currentTitle=""
        currentGame=""
        entry=null
        session.pending=[]
        session.shown=[]
        session.attachment=""
    }
    property double steamStart:0
    readonly property bool steamHandoff:steamStart>0 && !!entry && !entry.streamKey && entry.uid.startsWith("steam:")
    property bool openedFromLibrary: false
    property bool tracking: false
    property bool starting: false
    // The launcher accepting a request does not mean a game frame is visible.
    property bool opening: false
    property bool quietLaunch: false
    property bool offerWindows: false
    property var openingEntry: null
    readonly property bool openingVisible: opening && !choosing && !locked && active && !!openingEntry &&
        (Controllers.page === "library" || !Controllers.page)
    readonly property var openingScene: presentation.item?.openingScene || null
    function dismissOpening() {
        opening = false
        offerWindows = false
        handoffLimit.stop()
        returnLimit.stop()
        readyFade.stop()
    }
    Timer {
        id: returnLimit
        interval: 1600
        onTriggered: root.dismissOpening()
    }
    Timer {
        id: readyFade
        running: root.opening && !root.entry && root.library && !!root.browser?.game && root.browser.settled
        interval: 320
        onTriggered: root.dismissOpening()
    }
    function handoff() {
        if (!opening || starting || !Controllers.gameId) return
        // The compositor announces a match before mapping is complete.
        // Release the launch surface, then focus the admitted game as on resume.
        if (isolated && gameVisible && openingVisible && !leaving) {
            resume()
            return
        }
        if (gameVisible || (!isolated && activeWindow && !startingWindows.includes(activeWindow)))
            dismissOpening()
    }
    onActiveWindowChanged: {
        if(activeWindow!==unconfirmedWindow)unconfirmedWindow=null
        handoff()
    }
    onChoosingChanged: if(choosing && Controllers.managed && !Controllers.exclusive && play.running)
        play.control({overlay:true})
    Timer {
        id: handoffLimit
        interval: 15000
        onTriggered: root.checkHandoff()
    }
    function checkHandoff() {
        if(!opening || starting || gameVisible) return
        // A protected launch already has a 45 s recovery deadline. Avoid
        // interrupting it with a second screen containing no game windows.
        if(!isolated) dismissOpening()
        else if(!closing.running) offerWindows=true
    }
    property var launchError:null
    property bool matchingWindow: false
    property string awaitingWindow: ""
    function recordOpening() {
        if(!awaitingWindow || !gameVisible || (entry?.streamKey && !streamReady) || awaitingWindow!==entry?.uid || !session.active || leaving ||
            locked || !active || Controllers.locked || attaching || runningState.busy) return
        const uid=awaitingWindow
        awaitingWindow=""
        recent.queue=recent.queue.concat([uid])
        recent.store()
    }
    Process {
        id:recent
        property var queue:[]
        property bool saved:false
        function store() {
            if(running || !queue.length)return
            command=["@python@",Quickshell.shellDir+"/tahoedock/games.py","opened",queue[0]]
            queue=queue.slice(1)
            saved=false
            running=true
        }
        stdout:SplitParser {onRead:line=>recent.saved=line.trim()==="true"}
        onExited:code=>{
            if((code!==0 || !saved) && root.active && !root.locked && !Controllers.locked)
                Controllers.notification(I18n.tr("QuickGaming"),I18n.tr("The game started, but couldn’t be added to recent games."),-1)
            if(queue.length)Qt.callLater(store)
        }
    }
    property bool suppressReturn: false
    property int childPid: 0
    property var startingWindows: []
    property var unconfirmedWindow: null
    readonly property var activeWindow: ToplevelManager.activeToplevel
    readonly property var windows: ToplevelManager.toplevels.values
    readonly property string appId: String(activeWindow?.appId || "").slice(0,400)
    function normal(value) { return String(value || "").trim().toLowerCase().replace(/\.desktop$/,"") }
    function windowInfo(handle,top=null) {
        const ipc=(top || (handle && Hyprland.toplevels.values.find(h=>h.wayland===handle)))?.lastIpcObject
        const process=AppRegistry.clients[String(ipc?.pid)]
        const ids=[handle?.appId,ipc?.class,ipc?.initialClass,process?.key].map(normal).filter(Boolean)
        const keys=ids.map(k=>normal(AppRegistry.entries[k]?.key)).filter(Boolean)
        const shared=ids.concat(keys).some(k=>["steam","steam.exe","steamwebhelper","steamwebhelper.exe","steamwebhelper.sh",
            "steam.sh","steam-runtime-launcher-interface","com.valvesoftware.steam","epicgameslauncher",
            "epicgameslauncher.exe","epic-games-launcher","com.epicgames.launcher","heroic","com.heroicgameslauncher.hgl",
            "lutris","net.lutris.lutris","bottles","com.usebottles.bottles","faugus-launcher","io.github.faugus.faugus-launcher",
            "org.quickintosh.quickgaming","org.quickshell","org.quickintosh.settings"].includes(k))
        const game=!shared && (ids.some(k=>/^steam_app_[1-9]\d*$/.test(k) || AppRegistry.entries[k]?.categories?.includes("Game")) ||
            process?.categories?.includes("Game")===true)
        return {ids:ids.concat(keys),pid:ipc?.pid || 0,game:game,shared:shared,name:process?.name || ""}
    }
    property var attachedHandle:null
    function attachGame(target,notify=true) {
        // Preserve an existing launch worker if the user left QuickGaming
        // with a game running and has just returned to the same window.
        closing.stop()
        waitingForWindow.stop()
        if (entry && entry.uid!==target.item.uid) {
            // The new attachment has already been verified by the compositor.
            // Detach the old supervisor without terminating its game.
            const addresses=session.shown
            const attached=session.attachment
            if(play.running)detachWorker()
            clearForeground()
            session.shown=addresses
            session.attachment=attached
            savedView={}
        }
        attachedHandle=target.handle
        if (!entry) {
            childPid=target.pid
            tracking=false
            entry=Object.assign({},target.item,{name:target.name})
        }
        matchingWindow=true
        openedFromLibrary=true
        suppressReturn=false
        Controllers.gameProfile=entry.profile || ""
        Controllers.gameId=entry.uid
        Controllers.currentTitle=target.name
        currentGame=target.name
        selection=entry.uid
        Controllers.sync()
        if(notify)showStatus(I18n.tr("QuickGaming is on"),currentGame,"",target.screen)
    }
    function matches(handle) {
        if(!entry || !handle) return false
        if (isolated) {
            const top=Hyprland.toplevels.values.find(t=>t.wayland===handle)
            return session.shown.includes(session.address(top))
        }
        if(attachedHandle)return handle===attachedHandle
        return launchMatches(entry,windowInfo(handle),tracking?childPid:0)
    }
    function launchMatches(item,info,pid) {
        if(!item.media && info.shared)return false
        // A launcher PID or generic class must never override a different Steam title.
        const steam=/^steam:([1-9]\d*)$/.exec(item.uid)
        if(steam && info.ids.some(id=>/^steam_app_[1-9]\d*$/.test(id) && id!=="steam_app_"+steam[1]))return false
        return (pid>0 && info.pid===pid) ||
            !!item.applications?.some(k=>normal(k) && info.ids.includes(normal(k)))
    }
    // Launcher windows and transient splash screens do not establish identity.
    // Keep direct games in control even when the desktop shortcuts are enabled.
    readonly property bool gameWindow: active && !locked && (!!activeWindow || !!Hyprland.activeToplevel) &&
        windowInfo(activeWindow,Hyprland.activeToplevel).game
    // Preserve direct input on an uncertain handoff without advertising a running game.
    Binding {target:Controllers;property:"uncertainHandoff";value:!!root.activeWindow && root.activeWindow===root.unconfirmedWindow}
    Binding {target:Controllers;property:"gameWindowReady";value:!!root.entry && root.gameVisible && !root.starting}
    Binding {target:Controllers;property:"externalGame";value:root.gameWindow}
    Binding {target:Controllers;property:"launchPending";value:root.starting}
    Binding {target:Controllers;property:"waitingForGame";value:root.session.prepared && !root.gameVisible &&
        !Controllers.managed && (root.openingVisible || root.choosing)}
    readonly property var gameHandle: entry ? windows.find(w=>matches(w)) || null : null
    // A Steam bootstrap and the actual game can have different handles.
    // Only request fullscreen on arrival, leaving later user changes intact.
    onGameHandleChanged: if(gameHandle) Qt.callLater(fullscreenLaunch)
    function fullscreenLaunch() {
        const target=gameHandle
        if(!active || locked || Controllers.locked || leaving || attaching || attachedHandle ||
           runningState.busy || !openedFromLibrary || !entry || entry.media ||
           entry.uid!==Controllers.gameId || !target || !windows.includes(target) ||
           startingWindows.includes(target) || !matches(target) || target.fullscreen)return
        target.fullscreen=true
    }
    readonly property bool gameVisible: isolated ? session.shown.length>0 : !!gameHandle
    readonly property bool gameFocused:gameVisible && (isolated ?
        session.shown.includes(session.address(Hyprland.activeToplevel)) : !!activeWindow && matches(activeWindow))
    readonly property string activeTitle: currentGame || (gameWindow ? AppRegistry.name(appId) : "")
    onAppIdChanged: {
        if(!active || locked) return
        Controllers.applicationId=appId
        if(!Controllers.page && !Controllers.gameId && !Controllers.busy)
            appChanged.restart()
    }
    Timer {
        id:appChanged
        interval:220
        onTriggered: if (root.active && !root.locked && !Controllers.page && !Controllers.gameId && !Controllers.busy && !Controllers.externalSettings) Controllers.sync()
    }
    onGameVisibleChanged: {
        if(runningState.busy || attaching)return
        if(gameVisible) {
            waitExpired=false
            offerWindows=false
            closing.stop()
            if(Controllers.managed && Controllers.exclusive && play.running && !Controllers.page)play.control({overlay:false})
            waitingForWindow.stop()
            matchingWindow=true
            recordOpening()
            handoff()
        } else if(matchingWindow && !tracking && Controllers.gameId) {
            if(steamHandoff && Date.now()-steamStart<30000 && isolated && !Controllers.page && !leaving) {
                openingEntry=entry
                opening=true
                handoffLimit.restart()
            }
            closing.waitForReplacement()
        }
    }
    Timer {
        id:closing
        // A short-lived bootstrap window can close before Proton maps the game.
        interval:1200
        function waitForReplacement() {
            interval=root.steamHandoff && Date.now()-root.steamStart<30000 ? 18000 : 1200
            restart()
        }
        onTriggered: if(root.entry && !root.tracking && !root.gameVisible) root.endGame(true)
    }
    property bool waitExpired:false
    Timer {
        id:waitingForWindow
        interval:45000
        onTriggered: root.windowTimeout()
    }
    function cancelLaunch() {
        if (!entry || !active || locked || Controllers.locked || gameVisible) return
        if (!starting && !opening && !choosing) return
        // A store may already have accepted the request. Never kill a shared launcher.
        if (starting && play.running) play.control({launch:false})
        if (play.running) detachWorker()
        starting=false
        dismissOpening()
        endGame()
        if (session.active && !runningState.others.length) {
            Controllers.pageTrail=[]
            Controllers.page="library"
        }
    }
    function stopWaiting() {
        if (!choosing || !entry || gameVisible || !active || locked || Controllers.locked) return
        cancelLaunch()
    }
    function windowTimeout() {
        if(!entry || gameVisible || !Controllers.gameId || (!isolated && tracking)) return
        // A launcher may exit before its game creates a window. Never steal
        // focus on a timeout or assume a new foreground app is safe to control.
        if(isolated) {
            // Keep the handoff armed if the game arrives while recovery is shown.
            waitExpired=true
            handoffLimit.stop()
            return
        }
        if(activeWindow && !startingWindows.includes(activeWindow) && !windowInfo(activeWindow).shared)unconfirmedWindow=activeWindow
        suppressReturn=true
        endGame()
        if(active && !locked) Controllers.notification(I18n.tr("QuickGaming"),I18n.tr("Game window not identified. You can reopen the library."),-1)
    }
    function startGame(item,direct,view) {
        if(!item || socialSession.signingIn || opening || startingConsole || confirmingExit || locked || !active || play.running ||
           Controllers.gameId || starting || (!session.active && Controllers.externalGame) || item.available===false) return
        if(socialSession.modifying && socialSession.item?.uid===item.uid) {
            if(browser)browser.blocked="copy"
            return
        }
        if(item.managed && !direct && (Controllers.devices.some(p=>p.steam || ["HHD","joycond"].includes(p.origin)))) {
            browser.blocked="busy"
            return
        }
        if(!session.prepared) {
            if(browser)browser.failed=true
            return
        }
        launchError=null
        waitExpired=false
        steamStart=Date.now()
        startingWindows=Array.from(windows)
        savedView=view
        entry=item
        matchingWindow=gameVisible
        starting=true
        openingEntry=item
        quietLaunch=isolated && !SettingsPreferences.accessibility.gamingOpening
        opening=quietLaunch || SettingsPreferences.accessibility.gamingOpening
        openedFromLibrary=true
        suppressReturn=false
        play.command=["@python@",Quickshell.shellDir+"/tahoedock/play.py",item.uid,"--ready"].concat(direct?["--direct"]:[]).concat(item.streamKey?["--stream="+item.streamKey]:[])
        play.running=true
    }
    function endGame(confirmed=false) {
        if (confirmed && matchingWindow && entry && !gameVisible)socialSession.windowGone(entry.uid)
        handoffLimit.stop()
        const show=openedFromLibrary && !suppressReturn && !root.locked && root.active && !Controllers.locked &&
            (!Controllers.page || Controllers.page==="overlay")
        closing.stop()
        waitingForWindow.stop()
        clearStatus()
        session.reset()
        startingWindows=[]
        openedFromLibrary=false
        clearForeground()
        if(!show && Controllers.page==="overlay" && !Controllers.directSection)Controllers.page=""
        if (runningState.others.length)Qt.callLater(runningState.restoreNewest)
        if(show && (session.active || !gameWindow)) {
            if (Controllers.protectedGame && session.active) Controllers.page="library"
            else Controllers.open("library")
            if (opening) returnLimit.restart()
        } else {
            dismissOpening()
            if(!Controllers.page || Controllers.route==="direct") Controllers.sync()
        }
    }
    function resume() {
        dismissOpening()
        const expected=entry?.uid || ""
        Controllers.page=""
        // The overlay has exclusive keyboard focus until its surface is
        // unmapped. Activate only the game the user just selected.
        if(expected && !locked) {
            refocus.uid=expected
            refocus.restart()
        }
    }
    Timer {
        id:refocus
        property string uid:""
        interval:95
        onTriggered:{
            const target=root.gameHandle
            if(root.locked || !root.active || Controllers.locked || Controllers.page || root.running.busy || uid!==root.entry?.uid)return
            if(root.isolated) {
                const top=target ? Hyprland.toplevels.values.find(t=>t.wayland===target) : null
                const assigned=root.session.address(top) || root.session.shown[0]
                if(root.session.shown.includes(assigned))root.session.send({action:"focus",address:assigned})
                return
            }
            if (target && root.windows.includes(target) && target===root.gameHandle)target.activate()
        }
    }
    function controllerShortcut(code) {
        if(!active || locked || Controllers.locked || Controllers.overlayBlocked || Controllers.busy ||
            startingConsole || openingVisible || choosing || confirmingExit || runningState.busy || testing)return
        // Media keys deliberately share the player's queue and do not steal
        // focus or bring a new surface over the current game.
        if(code===117 || code===118 || code===120) {
            if(code===117 && MprisState.canTogglePlaying)MprisState.togglePlaying()
            else if(code===118 && MprisState.canGoNext)MprisState.next()
            else if(code===120 && MprisState.canGoPrevious)MprisState.previous()
            return
        }
        if((Controllers.editingText && !(code===119 && library && browser?.keyboard)) || runningState.visible || market.visible || audioSession.visible ||
           socialSession.visible || recorder.browsing || overlay?.subview?.typing ||
           browser?.editing || browser?.blocked || browser?.launchError || browser?.cloud?.visible || browser?.preferences?.typing)return
        if(code===114){
            if(!Controllers.page){activation.open();return}
            if(!immersive || overlay?.section || browser?.tool>=0 || browser?.preferences?.nested)return
            if(!library)leaveGame("library")
            Qt.callLater(()=>{if(root.library && !root.locked && !Controllers.locked)root.browser?.go(0)})
        } else if(code===119 && library && browser && !browser.settingsOpen && browser.tool<0 && !browser.covered) {
            if(!browser.keyboard && (browser.home || browser.mediaHome))browser.go(1)
            if(browser.keyboard)browser.finishSearch(browser.query)
            else browser.keyboard=true
        } else if((code===115 || code===116) && Controllers.page==="overlay" && overlay && gameVisible &&
                  (!overlay.section || overlay.section==="capture" && !overlay.subview?.mode)) {
            if(code===116){
                if(CaptureState.enabled && !CaptureState.opened && !CaptureState.busy && !CaptureState.scrolling)captureScreen()
                return
            }
            if(!recorder.canRecord)return
            if(!overlay.section)overlay.openSection("capture")
            Qt.callLater(()=>{
                if(!root.locked && !Controllers.locked && !Controllers.overlayBlocked && Controllers.page==="overlay" &&
                   root.overlay?.section==="capture" && !root.overlay.subview?.mode && recorder.canRecord)
                    root.overlay.subview?.sheet.command(0,0)
            })
        }
    }
    function captureScreen() {
        if(locked || !active || Controllers.locked || Controllers.page!=="overlay") return
        Controllers.page=""
        Qt.callLater(()=>{
            if(root.active && !root.locked && !Controllers.locked && !Controllers.page &&
               CaptureState.enabled && !CaptureState.opened && !CaptureState.busy && !CaptureState.scrolling)
                CaptureState.open("fullscreen")
        })
    }
    Connections {
        target:CaptureState
        enabled:root.immersive && !!root.entry && !root.locked
        function onScreenshotSaved(path) {
            if(path && !Controllers.page && !Controllers.locked) {
                root.showStatus(I18n.tr("Screenshot saved"),root.activeTitle,"capture",root.monitor)
                if(root.community.prepared)root.community.post("notice",{kind:"screenshot",title:root.activeTitle,silent:true})
            }
        }
    }
    property string pendingLauncher: ""
    function openLauncher(uid) {
        if(!active || !library || locked || Controllers.locked || Controllers.protectedGame || !uid)return
        pendingLauncher=uid
        leaveGame("")
        Qt.callLater(flushLauncher)
    }
    function flushLauncher() {
        if(!pendingLauncher || sessionState.stopping)return
        const uid=pendingLauncher
        pendingLauncher=""
        if(locked || Controllers.locked || !active || Controllers.page || sessionState.wanted || Controllers.protectedGame)return
        Quickshell.execDetached(["@python@",Quickshell.shellDir+"/tahoedock/games.py","properties",uid])
    }
    function leaveGame(destination) {
        if(!active || locked || Controllers.locked) return
        confirmingExit=false
        entering=false
        activation.cancel()
        launchError=null
        clearStatus()
        // Changing the visible surface is not evidence that a game exited.
        // Keep tracking it and keep SDL in direct mode until its actual end.
        if(destination==="library") {
            if(Controllers.protectedGame) {
                Controllers.pageTrail=[]
                Controllers.page="library"
            } else Controllers.open("library")
        } else {
            if(recorder.finishBeforeExit())return
            runningState.retain()
            awaitingWindow=""
            leaving=true
            suppressReturn=true
            dismissOpening()
            Controllers.pageTrail=[]
            Controllers.page=""
            if(Controllers.managed && play.running) play.control({release:true})
            session.leave()
        }
    }
    function onMessage(m) {
        if(detaching) return
        if(m.ready) {
            if(entry && session.active) session.begin(entry)
            else play.control({launch:false})
            return
        }
        if(m.blocked || m.cloudError) {
            if(m.cloudError && entry && library && !locked && !leaving)
                launchError=Object.assign({},entry,{cloudError:m.cloudError})
            session.reset()
            dismissOpening()
            starting=false
            entry=null
            startingWindows=[]
            openedFromLibrary=false
            if(browser) browser.blocked=m.blocked || ""
            Qt.callLater(runningState.restoreNewest)
            return
        }
        if(m.launched) {
            awaitingWindow=entry.uid
            if(entry.streamKey && typeof m.inputChannel==="string" && /^[a-f0-9]{32}$/.test(m.inputChannel))
                entry=Object.assign({},entry,{inputChannel:m.inputChannel})
            childPid=Number(m.pid || 0)
            tracking=!!m.tracking
            Controllers.managed=!!m.managed
            Controllers.gameProfile=entry.profile || ""
            Controllers.gameId=entry.uid
            Qt.callLater(fullscreenLaunch)
            starting=false
            Controllers.sync()
            if(!gameVisible) {
                if(matchingWindow && !tracking) closing.waitForReplacement()
                else if(isolated || !tracking) waitingForWindow.restart()
            }
            Controllers.currentTitle=entry.name
            selection=entry.uid
            currentGame=entry.name
            recordOpening()
            Controllers.page=""
            if (opening) {
                handoffLimit.restart()
                handoff()
            }
            if(locked && play.running) play.control({release:true})
            return
        }
        if(m.finished) {
            // A wrapper may exit before its actual game window. Continue the
            // compositor lease and direct input until that last window closes.
            tracking=false
            if(!entry || gameVisible)return
            if(matchingWindow) {
                closing.waitForReplacement()
            } else if(m.failed || !session.active || leaving) {
                if(m.failed && session.active && openedFromLibrary && !suppressReturn && !leaving && !locked)launchError=entry
                endGame()
            } else if(isolated) {
                if(!waitingForWindow.running && !waitExpired)waitingForWindow.restart()
            } else {
                // The unprotected test backend has no compositor events.
                // Give a wrapper's new surface a chance to map here too.
                closing.waitForReplacement()
            }
            return
        }
        if(m.released!==undefined) {
            Controllers.managed=false
            Controllers.exclusive=false
            if(m.lost || !m.released) {
                error=true
                if(!locked) Controllers.notification(I18n.tr("QuickGaming"),I18n.tr("Check your InputPlumber profile."),-1)
            }
            return
        }
        if(!Controllers.managed || locked || !active) return
        if(m.overlay!==undefined) {
            Controllers.exclusive=!!m.overlay
            if(m.overlay && !choosing && !Controllers.gameWindowReady)play.control({overlay:false})
            else if(m.overlay && !choosing) Controllers.open("overlay")
            else Controllers.page=""
        }
        if(m.button!==undefined) {
            if(choosing && Controllers.exclusive && m.down) {
                if(m.button===5)play.control({overlay:false})
                else presentationChoices?.navigate(m.button)
            } else Controllers.managedInput(m.button,m.down)
        }
    }
    Process {
        id:play
        stdinEnabled:true
        function control(message) { if(running) {write(JSON.stringify(message)+"\n")} }
        stdout:SplitParser {
            onRead: line=>{
                try { root.onMessage(JSON.parse(line)) }
                catch(_) { root.error=true }
            }
        }
        onExited: (code,status)=>{
            if(root.detaching) {
                root.detaching=false
                Qt.callLater(runningState.commit)
                return
            }
            if(code!==0) {
                if(root.starting && root.entry && root.library && !root.leaving && !root.locked) root.launchError=root.entry
                if(root.tracking) {
                    if(root.isolated && root.gameVisible) {
                        root.tracking=false
                        Controllers.managed=false
                        Controllers.exclusive=false
                    } else {root.suppressReturn=true;root.endGame()}
                }
                root.error=true
            }
            if(root.starting) {
                root.session.reset()
                root.dismissOpening()
                root.entry=null
                root.startingWindows=[]
                root.openedFromLibrary=false
                root.starting=false
                Qt.callLater(runningState.restoreNewest)
            }
        }
    }
    onActiveChanged: {
        if(!active)suspendGame()
        Qt.callLater(syncSession)
    }
    onLockedChanged: if(locked) suspendGame()
    function suspendGame() {
        activation.cancel()
        launchError=null
        clearStatus()
        entering=false
        confirmingExit=false
        dismissOpening()
        suppressReturn=true
        if(Controllers.managed && play.running) play.control({release:true})
        Controllers.exclusive=false
        Controllers.managed=false
    }
    property var libraryArt:null
    property string selection: ""
    property string currentGame: ""
    readonly property var browser: presentation.item?.browser || null
    readonly property var presentationExit: presentation.item?.exitView || null
    readonly property var presentationChoices: presentation.item?.choices || null
    readonly property bool keyboard: !!browser?.keyboard
    readonly property string search: browser?.search || ""
    property bool error: false
    readonly property bool overlayFromLibrary: Controllers.page==="overlay" && Controllers.pageTrail.includes("library")
    readonly property string monitor: sessionState.wanted && sessionState.monitor ? sessionState.monitor : SettingsPreferences.accessibility.gamingMonitor
    readonly property var overlay:presentation.item?.overlay || null
    // The coordinator outlives each dynamically loaded sheet. A loader
    // changing its source must never count as opening the notification inbox.
    Binding {
        target: NotifService
        property: "readingInGame"
        value: root.active && !root.locked && !Controllers.locked && Controllers.page==="overlay" &&
               !!root.overlay?.visible && root.overlay.section==="inbox" && !!root.overlay.subview?.visible &&
               !root.community.visible && !root.commerce.visible && !root.audio.visible && !root.confirmingExit && !root.running.visible
    }
    signal requestPanel(string name)
    readonly property bool library: Controllers.page === "library"
    readonly property bool testing: Controllers.page === "controllers"
    readonly property var pad: Controllers.pad
    Binding { target: Controllers; property:"typing"; value:!!root.browser?.preferences?.typing || !!root.overlay?.subview?.typing || !!root.clipsView?.shelf?.editing || !!root.overlay?.subview?.shelf?.editing || !!root.socialView?.typing || !!root.musicHub?.typing || !!root.shop?.typing || !!root.browser?.keyboard || !!root.browser?.editor?.typing || !!root.browser?.editor?.filePicker?.typing || !!root.padPanel?.typing ||
        !!root.padPanel?.studio?.presets?.typing || !!root.padPanel?.studio?.navigation?.typing || !!root.padPanel?.filePicker?.typing }
    Binding { target: Controllers; property: "enabled"; value: root.active }
    Binding { target: Controllers; property: "locked"; value: root.locked || !root.active }
    Connections {
        target: Controllers

        function onQuickGamingRequested() { activation.open() }
        function onGamingAction(code) { root.controllerShortcut(code) }
        function onFailure() { if(!root.testing) root.error = true }
        function onChangeOverlay(enabled) { if(play.running) play.control({overlay:enabled}) }
        function onPageChanged() {
            if(!Controllers.page)root.confirmingExit=false
            else {
                if(root.attaching)activation.cancel()
                root.clearStatus()
            }
            Qt.callLater(root.syncSession)
            root.error = false
            if (Controllers.page && Controllers.page !== "library") root.dismissOpening()
            if (!Controllers.page) {
                if(Controllers.managed && Controllers.exclusive && play.running) play.control({overlay:false})
            }
        }
        function onAction(button, player) {
            if (!Controllers.exclusive && player !== (Controllers.driver?.player || root.pad?.player || 1)) return
            if (root.startingConsole) {
                if(button===1) root.leaveGame("")
                return
            }
            if (runningState.visible) {root.runningView?.navigate(button);return}
            if (root.confirmingExit) {
                root.presentationExit?.navigate(button)
                return
            }
            if (recorder.browsing) {
                if(!Controllers.overlayBlocked)root.clipsView?.navigate(button)
                return
            }
            if (socialSession.visible) {
                if(!Controllers.overlayBlocked)root.socialView?.navigate(button)
                return
            }
            if (audioSession.visible) {
                if(!Controllers.overlayBlocked)root.musicHub?.navigate(button)
                return
            }
            if (market.visible) {
                if(!Controllers.overlayBlocked)root.shop?.navigate(button)
                return
            }
            if (root.openingVisible) {
                if(button===1)root.cancelLaunch()
                return
            }
            if (root.choosing && !Controllers.page) {
                root.presentationChoices?.navigate(button)
                return
            }
            if (root.library) root.browser?.navigate(button)
            else if (Controllers.page==="overlay" && !Controllers.overlayBlocked) {
                root.overlay?.navigate(button)
            }
        }
    }
    function back() {
        if(openingVisible || choosing) {cancelLaunch();return}
        if (runningState.visible) runningState.dismiss()
        else if (confirmingExit) cancelExit()
        else if (recorder.browsing) clipsView?.back()
        else if (socialSession.visible) socialView?.back()
        else if (audioSession.visible) musicHub?.back()
        else if (market.visible) shop?.back()
        else if(startingConsole)leaveGame("")
        else if (library) browser?.back()
        else Controllers.popPage()
    }
    LazyLoader {
        active: root.immersive && !root.locked && SettingsPreferences.accessibility.gamingAlerts
        GameNotice { coordinator: root }
    }
    // Resolve the presentation file only while a gaming surface is visible.
    // The launcher, window matching and input protection outlive the window.
    LazyLoader {
        id:presentation
        active:root.active && !root.locked && (Controllers.page!=="" || root.openingVisible || root.choosing)
        source:Qt.resolvedUrl("GamingWindow.qml")
    }
    Binding {
        target:presentation.item
        property:"coordinator"
        when:!!presentation.item
        value:root
    }
}
