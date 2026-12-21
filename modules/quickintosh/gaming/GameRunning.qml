pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Hyprland
import qs.services

// One owner for transitions between games. A parked game remains alive.
// Its window address is valid only for this compositor lease.
Scope {
    id: sessions
    required property var host
    readonly property var lease:host.session
    property var others:[]
    // The shell may outlive multiple compositor leases. A toplevel handle
    // retains identity only while that exact native object remains alive.
    property var retained:[]
    property var rechecking:[]
    function nameFor(item) {
        return item.name || (item.uid.startsWith("steam:")?"Steam · "+item.uid.slice(6):I18n.tr("Current game"))
    }
    function discover(windows,items,activeId) {
        const rows=retained.filter(row=>row.handle && host.windows.includes(row.handle))
        const seen=new Set(rows.map(row=>row.item.uid))
        for(let i=0;i<windows.length && rows.length<32;i++){
            const window=windows[i]
            const game=items[i]
            if(!window.handle || !host.windows.includes(window.handle) || !game?.uid || game.hidden || game.media ||
                    game.uid===activeId || seen.has(game.uid) || rows.some(row=>row.handle===window.handle))continue
            rows.push(Object.assign({},window,{item:Object.assign({},game,{name:nameFor(game)})}))
            seen.add(game.uid)
        }
        retained=rows
    }
    function retain() {
        if(!lease.active || busy)return
        const rows=[snapshot(),...others,...retained]
        const seen=new Set()
        retained=rows.filter(row=>{
            if(!row?.handle || !host.windows.includes(row.handle) || seen.has(row.item.uid))return false
            seen.add(row.item.uid)
            return true
        }).slice(0,32)
        if(foreground && host.gameHandle)host.attachedHandle=host.gameHandle
    }
    function recover() {
        if(!lease.prepared || host.attaching || host.leaving || host.locked || Controllers.locked || !retained.length)return
        for(const row of retained){
            if(row.item.uid===foreground?.uid || !row.handle || !host.windows.includes(row.handle) ||
                rechecking.some(other=>other.item.uid===row.item.uid) || others.some(other=>other.item.uid===row.item.uid))continue
            if(lease.isolatedTest) {
                others=others.concat([row])
                continue
            }
            const top=Hyprland.toplevels.values.find(t=>t.wayland===row.handle)
            const address=lease.address(top)
            const pid=top?.lastIpcObject?.pid
            if(!address || !row.addresses.includes(address) || !(pid>1) || row.clientPid!==pid)continue
            const item=Object.assign({},row,{addresses:[address]})
            rechecking=rechecking.concat([item])
            if(!lease.send({action:"remember",address:address,pid:pid}))rechecking=rechecking.filter(i=>i!==item)
        }
        if(!foreground && others.length)Qt.callLater(restoreNewest)
    }
    function recovered(address,ok) {
        const row=rechecking.find(item=>item.addresses.includes(address))
        if(!row)return
        rechecking=rechecking.filter(item=>item!==row)
        if(ok && row.handle && host.windows.includes(row.handle) && row.item.uid!==foreground?.uid && lease.prepared &&
                !others.some(item=>item.item.uid===row.item.uid)){
            others=others.concat([row])
            if(!foreground)Qt.callLater(restoreNewest)
        }
    }
    property var transaction:null
    property var pendingLaunch:null
    property string page:""
    property string selectedId:""
    property string closingId:""
    property string closeFrom:"current"
    property var marked:null
    // Keep the specific window chosen at confirmation. A stale reference may
    // cancel the action, never redirect it to a different game or a dialog.
    function sameWindow(a,b) {
        if(!a || !b || a.item.uid!==b.item.uid)return false
        if(lease.isolatedTest)return !!a.handle && b.handle===a.handle && host.windows.includes(a.handle)
        return !!a.addresses[0] && b.addresses.includes(a.addresses[0]) && (!a.handle || b.handle===a.handle)
    }
    function gameRef(uid) {
        const ref=foreground?.uid===uid ? snapshot() : others.find(row=>row.item.uid===uid)
        if(!ref)return null
        return Object.assign({},ref,{addresses:ref.addresses.slice()})
    }
    function askClose(uid,from) {
        if(!canSwitch || closingId || !uid || !["current","list"].includes(from))return
        const ref=gameRef(uid)
        if(!ref){rejected=true;return}
        rejected=false
        closeFrom=from
        selectedId=uid
        marked=ref
        page="close"
    }
    function viewPending(uid="") {
        if(!pendingLaunch || busy || !games.length)return
        selectedId=uid || foreground?.uid || games[0].uid
        page=games.length>1?"list":"current"
    }
    property bool rejected:false
    readonly property bool busy:!!transaction
    readonly property bool recovering:lease.prepared && (rechecking.length>0 || (busy && transaction.automatic))
    readonly property bool visible:!!page
    readonly property var foreground:host.entry && Controllers.gameId===host.entry.uid && !host.starting &&
        (host.matchingWindow || host.gameVisible) ?
        host.entry : null
    readonly property var games:(foreground ? [foreground]:[]).concat(others.map(row=>row.item))
    readonly property var selected:games.find(item=>item.uid===selectedId) || foreground || games[0] || null
    readonly property bool canSwitch:!!foreground && host.gameVisible && lease.prepared && !host.starting &&
        !host.opening && !host.locked && !Controllers.locked && !host.attaching && !busy
    signal play(var item,bool direct,var position)
    signal windowGone(string uid)
    function snapshot() {
        const shown=lease.shown.slice()
        const handle=host.gameHandle
        if (!foreground || !host.gameVisible || (!shown.length && !lease.isolatedTest)) return null
        const top=handle && Hyprland.toplevels.values.find(t=>t.wayland===handle)
        return {item:foreground, addresses:shown, handle:handle, pid:host.childPid,
                clientPid:top?.lastIpcObject?.pid || 0, view:host.savedView}
    }
    function reset() {
        watchdog.stop()
        closing.stop()
        returnGame.stop()
        marked=null
        transaction=null
        pendingLaunch=null
        closingId=""
        others=[]
        rechecking=[]
        page=""
        selectedId=""
        rejected=false
    }
    function manage(uid="") {
        if (busy || !games.length) return
        marked=null
        selectedId=uid || foreground?.uid || games[0].uid
        rejected=false
        pendingLaunch=null
        page=uid || games.length===1 ? "current":"list"
    }
    function dismiss() {
        if (busy) return
        if (page==="closing") {page=games.length>1?"list":"current";return}
        if (page==="close" || page==="failed") {
            marked=null
            rejected=false
            page=closeFrom==="list" && games.length>1?"list":"current"
            return
        }
        if (page==="current" && games.length>1) {page="list";return}
        if (pendingLaunch && page!=="warning" && games.length) {page="warning";return}
        dismissAll()
    }
    function dismissAll() {
        marked=null
        page=""
        pendingLaunch=null
        selectedId=""
        rejected=false
        host.browser?.forceActiveFocus()
        host.overlay?.restoreFocus()
    }
    function propose(item,direct,position) {
        if (busy || recovering || !item || visible) return
        marked=null
        if (foreground?.uid===item.uid) {host.resume();return}
        if (others.some(row=>row.item.uid===item.uid)) {switchTo(item.uid);return}
        if (host.community.modifying && host.community.item?.uid===item.uid) {
            if(host.browser)host.browser.blocked="copy"
            return
        }
        if (!games.length) {play(item,direct,position);return}
        selectedId=foreground?.uid || ""
        pendingLaunch={item:item,direct:direct,position:position}
        rejected=false
        page="warning"
    }
    function confirm() {
        if(!pendingLaunch || !canSwitch || page!=="warning")return
        const previous=snapshot()
        if (!previous) {rejected=true;return}
        request("store",previous,null)
    }
    function switchTo(uid, automatic=false) {
        if (busy || !lease.prepared || host.locked || Controllers.locked) return
        if (foreground?.uid===uid) {
            page=""
            pendingLaunch=null
            host.resume()
            return
        }
        const next=others.find(row=>row.item.uid===uid)
        if (!next || (foreground && !canSwitch)) {rejected=true;return}
        request("restore",snapshot(),next,automatic)
    }
    function request(action,previous,next,automatic=false) {
        const target=(next || previous)?.addresses?.[0] || ""
        transaction={action:action,previous:previous,next:next,target:target,automatic:automatic}
        rejected=false
        if (lease.isolatedTest) {
            Qt.callLater(()=>finish(action,target,true))
            return
        }
        if (!target || !lease.send({action:action,address:target})) {finish(action,target,false);return}
        watchdog.restart()
    }
    function finish(action,address,ok) {
        if (!transaction || transaction.action!==action || transaction.target!==address) return
        watchdog.stop()
        if (!ok) {
            const retry=transaction.automatic && transaction.next
            transaction=null
            if (retry) {
                others=others.filter(row=>row!==retry)
                if (others.length) Qt.callLater(restoreNewest)
            } else {rejected=true;if(page==="close")page="failed"}
            return
        }
        if (action==="close") {
            transaction=null
            closingId=marked?.item?.uid || ""
            marked=null
            pendingLaunch=null
            if(!closingId || closingId!==foreground?.uid || !host.gameVisible || host.locked || Controllers.locked){
                closingId=""
                page=""
                return
            }
            page="closing"
            closing.restart()
            returnGame.restart()
            return
        }
        // If play.py was supervising a launch, first release its optional
        // input profile. Its detached child process keeps running.
        watchdog.restart()
        host.detachWorker()
    }
    function commit() {
        if (!transaction) return
        const t=transaction
        watchdog.stop()
        transaction=null
        const next=t.next
        const closeAfterRestore=t.action==="restore" && !!marked && page==="close"
        const requested=marked
        let list=others.filter(row=>row!==next)
        if (t.previous && (lease.isolatedTest ? host.windows.includes(t.previous.handle) : t.previous.addresses.length))
            list.unshift(t.previous)
        const launch=pendingLaunch
        pendingLaunch=null
        selectedId=""
        page=""
        marked=null
        host.clearForeground()
        others=list
        if (next) {
            if (lease.isolatedTest ? !host.windows.includes(next.handle) : !next.addresses.length) {
                if (!others.length) {
                    lease.reset()
                    if (!host.library && !host.locked && !Controllers.locked)Controllers.open("library")
                } else restoreNewest()
                return
            }
            lease.shown=next.addresses.slice()
            host.restoreGame(next)
            if(closeAfterRestore && !host.locked && !Controllers.locked && Controllers.page) {
                selectedId=next.item.uid
                marked=requested
                page="close"
                Qt.callLater(()=>{if(page==="close" && marked===requested)sendClose()})
            } else if (!t.automatic && !host.locked && !Controllers.locked) host.resume()
        } else if (launch && host.library && !host.locked && !Controllers.locked) {
            play(launch.item,launch.direct,launch.position)
            if (!host.starting) restoreNewest()
        } else restoreNewest()
    }
    function restoreNewest() {
        if (busy || !others.length || foreground || host.locked || Controllers.locked || host.starting || !lease.active) return
        switchTo(others[0].item.uid,true)
    }
    function closeCurrent() {
        if (!canSwitch || closingId || page!=="close" || !marked) return
        if(!sameWindow(marked,gameRef(selectedId))){page="failed";rejected=true;return}
        if(foreground?.uid!==selectedId){
            // Restore the selected game through the compositor lease first.
            // A game may need to display its own save confirmation.
            switchTo(selectedId)
            return
        }
        sendClose()
    }
    function sendClose() {
        const current=snapshot()
        if(!canSwitch || !Controllers.page || !sameWindow(marked,current)) {
            marked=null
            rejected=true
            if(Controllers.page)page="failed"
            return
        }
        if(!lease.isolatedTest)current.addresses=[marked.addresses[0]]
        request("close",current,null)
        if(lease.isolatedTest && current.handle)current.handle.close()
    }
    function closed(address) {
        const active=transaction
        const items=others.slice()
        if(active?.previous)items.push(active.previous)
        for (const row of items) {
            if(!row.addresses.includes(address))continue
            row.addresses=row.addresses.filter(a=>a!==address)
            if(!row.addresses.length)windowGone(row.item.uid)
        }
        others=others.filter(row=>row.addresses.length || lease.isolatedTest)
    }
    onGamesChanged: {
        if (busy) return
        if (visible && !games.length) {page="";pendingLaunch=null;marked=null}
        else if (selectedId && !games.some(item=>item.uid===selectedId)) {
            selectedId=games[0]?.uid || ""
            marked=null
            if(page==="closing"){page="";pendingLaunch=null}
            else if(["close","failed","current"].includes(page))page=games.length>1?"list":"current"
        }
        if (closingId && !games.some(item=>item.uid===closingId)) {
            closingId=""
            closing.stop()
            returnGame.stop()
        }
    }
    Connections {
        target:sessions.lease
        function onRemembered(target,ok){sessions.recovered(target,ok)}
        function onPreparedChanged(){if(sessions.lease.prepared)Qt.callLater(sessions.recover)}
        function onSwitched(operation,target,ok) {sessions.finish(operation,target,ok)}
        function onWindowClosed(target) {sessions.closed(target)}
        function onWantedChanged() {if(!sessions.lease.wanted)sessions.reset()}
    }
    Connections {
        target:sessions.host
        function onWindowsChanged() {
            if(sessions.retained.length)sessions.retained=sessions.retained.filter(row=>row.handle && sessions.host.windows.includes(row.handle))
            if (sessions.lease.isolatedTest) {
                const missing=row=>!sessions.host.windows.includes(row.handle)
                const previous=sessions.transaction?.previous
                if(previous && missing(previous))sessions.windowGone(previous.item.uid)
                for(const row of sessions.others.filter(missing))sessions.windowGone(row.item.uid)
                if(sessions.others.length)sessions.others=sessions.others.filter(row=>!missing(row))
            }
        }
        function onAttachingChanged(){if(!sessions.host.attaching && sessions.lease.prepared)Qt.callLater(sessions.recover)}
        function onLockedChanged() {
            if (sessions.host.locked) {
                sessions.page=""
                sessions.marked=null
                sessions.pendingLaunch=null
            } else Qt.callLater(sessions.restoreNewest)
        }
    }
    Timer {
        id:watchdog;interval:5000
        onTriggered:{
            sessions.reset()
            sessions.lease.leave()
            sessions.host.error=true
        }
    }
    Timer {
        id:returnGame;interval:700
        onTriggered:{
            if(sessions.page!=="closing" || !sessions.closingId)return
            sessions.page=""
            if(sessions.host.active && !sessions.host.locked && !Controllers.locked &&
               sessions.foreground?.uid===sessions.closingId && sessions.host.gameVisible)sessions.host.resume()
        }
    }
    Timer {
        id:closing;interval:7500
        onTriggered:{
            if(sessions.closingId && sessions.closingId===sessions.foreground?.uid && sessions.host.gameVisible)
                sessions.host.showStatus(I18n.tr("The game is still running"),I18n.tr("Check for a save prompt."),"game")
            sessions.closingId=""
        }
    }
}
