pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import qs.services

// Only an explicit request runs the local identity check. The library and
// its full-screen layer are never constructed while a game is being attached.
Scope {
    id: activation
    required property var coordinator
    readonly property var lease: coordinator.session
    property var candidate: null
    property var pending: null
    readonly property bool busy: !!candidate || !!pending
    function available() {
        return coordinator.active && !coordinator.locked && !Controllers.locked &&
            !coordinator.starting && !coordinator.opening && !coordinator.confirmingExit
    }
    function open() {
        if (!available() || busy || identity.running || coordinator.startingConsole) return
        if (lease.active) {
            if (!Controllers.page && Controllers.gameId) Controllers.open("overlay")
            else if (!Controllers.gameId) Controllers.open("library")
            return
        }
        if (lease.wanted && !lease.failed) return
        const handle=coordinator.activeWindow
        const top=Hyprland.activeToplevel
        if (!handle && !top && !coordinator.windows.length) {
            openHome()
            return
        }
        if (!lease.isolatedTest) Hyprland.refreshToplevels()
        candidate={handle:handle,top:top,screen:Hyprland.focusedMonitor?.name || Quickshell.screens[0]?.name || ""}
        // Give a closing app search layer a chance to release focus and
        // collect a fresh compositor snapshot before deciding.
        settle.restart()
    }
    function unchanged() {
        if (!available() || !candidate) return false
        if (candidate.top) return Hyprland.activeToplevel===candidate.top
        return candidate.handle===coordinator.activeWindow && !Hyprland.activeToplevel
    }
    function identify() {
        if (!unchanged()) { cancel();return }
        const info=coordinator.windowInfo(candidate.handle,candidate.top)
        const address=lease.address(candidate.top)
        const background=[]
        const samples=[{ids:info.ids,pid:info.pid}]
        // Background PIDs are compared only to our own live players.
        // Keep the Wayland handles here to reject stale matches.
        for(const handle of coordinator.windows) {
            if(!handle || handle===candidate.handle || background.length>=32 ||
                    coordinator.running.retained.some(row=>row.handle===handle))continue
            const top=Hyprland.toplevels.values.find(t=>t.wayland===handle)
            if(top && top===candidate.top)continue
            const app=coordinator.windowInfo(handle,top)
            const addr=lease.address(top)
            if(app.shared || !app.ids.length || (!lease.isolatedTest && (!addr || !(app.pid>1))))continue
            const ids=[...new Set(app.ids.filter(id=>id.length<=400))]
            if(!ids.length)continue
            samples.push({ids:ids,pid:app.pid})
            background.push({handle:handle,addresses:addr?[addr]:[],clientPid:app.pid,pid:0,view:{}})
        }
        candidate=Object.assign({},candidate,{info:info,address:address,background:background})
        const existing=coordinator.running.retained.find(row=>row.handle && row.handle===candidate.handle &&
            (lease.isolatedTest || (row.clientPid===info.pid && row.addresses.includes(address))))
        const same=coordinator.entry && coordinator.gameVisible && candidate.handle &&
            candidate.handle===coordinator.gameHandle
        const known=existing?.item || (same ? coordinator.entry : null)
        if(known) {
            if(!background.length) {resolve(known);return}
            // A retained foreground says nothing about games started on
            // the desktop in between leases. Match only the new windows.
            candidate=Object.assign({},candidate,{known:known})
            samples[0]={ids:[],pid:0}
        }
        identity.payload=JSON.stringify(samples)
        identity.result=null
        identity.running=true
        deadline.restart()
    }
    function openHome() {
        // A game may still be open after the player switched to the desktop.
        // Re-admit it on the new lease without restarting it or updating recents.
        if(coordinator.entry && coordinator.gameVisible && !coordinator.running.retained.some(row=>
                row.item.uid===coordinator.entry.uid && row.handle===coordinator.gameHandle)){
            Controllers.open("overlay")
            return
        }
        if(coordinator.entry || Controllers.gameId) {
            coordinator.detachWorker()
            coordinator.clearForeground()
        }
        if(lease.failed)lease.leave()
        coordinator.leaving=false
        Controllers.open("library")
    }
    function resolve(item,others=[]) {
        if (!unchanged()) { cancel();return }
        const target=candidate
        if (others.length) coordinator.running.discover(target.background,others,item?.uid)
        if (!item) {
            candidate=null
            if (!target.info.game || target.info.shared) openHome()
            else failed(target.screen)
            return
        }
        if (!lease.isolatedTest && (!target.address || !(target.info.pid>1))) {
            candidate=null
            failed(target.screen)
            return
        }
        if (lease.failed) lease.leave()
        if (lease.wanted) {cancel();return}
        pending={item:item,handle:target.handle,screen:target.screen,pid:target.info.pid,address:target.address,
                 name:item.name || coordinator.running.nameFor(item)}
        candidate=null
        coordinator.leaving=false
        coordinator.entering=false
        Controllers.page=""
        lease.enter(target.screen,target.address,target.info.pid)
        Qt.callLater(check)
    }
    function check() {
        if (!pending) return
        if (!available() || !lease.wanted) {cancel();return}
        const target=pending
        if (lease.failed || lease.attachmentClosed || (lease.isolatedTest && !coordinator.windows.includes(target.handle))) {
            cancel()
            if (available()) failed(target.screen)
            return
        }
        if (!lease.prepared) return
        if (!lease.isolatedTest && !lease.shown.includes(target.address)) {cancel();return}
        coordinator.attachGame(target)
        pending=null
    }
    function failed(screen) {
        coordinator.showStatus(I18n.tr("QuickGaming couldn’t start"),I18n.tr("Try again with the game in focus."),"",screen)
    }
    function cancel() {
        candidate=null
        settle.stop()
        deadline.stop()
        if (identity.running) identity.running=false
        if (pending) {
            pending=null
            lease.leave()
        }
    }
    Timer {id:settle;interval:70;onTriggered:activation.identify()}
    Timer {
        id:deadline
        interval:5000
        onTriggered: {
            const screen=activation.candidate?.screen
            const current=activation.unchanged()
            activation.cancel()
            if(current)activation.failed(screen)
        }
    }
    Connections {
        target:activation.lease
        function onFailedChanged(){Qt.callLater(activation.check)}
        function onPreparedChanged(){Qt.callLater(activation.check)}
        function onAttachmentClosedChanged(){Qt.callLater(activation.check)}
    }
    Process {
        id:identity
        property string payload
        property var result:null
        command:["@python@",Quickshell.shellDir+"/tahoedock/games.py","windows",""]
        stdinEnabled:true
        onStarted:{write(payload+"\n");payload=""}
        stdout:SplitParser {
            onRead:line=>{
                try {identity.result=JSON.parse(line)} catch(_) {identity.result=null}
            }
        }
        onExited:code=>{
            deadline.stop()
            if (!activation.candidate) return
            if (code!==0 && !activation.candidate.known && activation.unchanged() && activation.candidate.info.game) {
                const screen=activation.candidate.screen
                activation.cancel()
                activation.failed(screen)
                return
            }
            const rows=code===0 && Array.isArray(result)?result:[]
            activation.resolve(activation.candidate.known || rows[0] || null,rows.slice(1))
        }
    }
}
