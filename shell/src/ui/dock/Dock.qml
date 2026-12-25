import qs.tahoedock
import QtQuick
import "../../tahoedock/AppIdentity.js" as AppIdentity
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import qs.services

Scope {
    id: dockRoot
    // A click immediately after the animation must see the new workspace.
    Connections { target: WindowManager; function onWindowStateChanged() { refreshMinimized.restart() } }
    Timer {
        id: refreshMinimized
        interval: 40
        onTriggered: dockRoot.readWindows()
    }

    // The compositor announces nearly everything the Dock shows.
    readonly property var windowEvents: ["openwindow", "movewindowv2", "changefloatingmode", "pin", "minimized",
                                         "activewindowv2", "fullscreen", "workspacev2", "activespecialv2", "focusedmonv2"]
    Connections {
        target: Hyprland
        function onRawEvent(event) {
            // Not restarted: windows and titles that never rest are still followed.
            if (event.name === "closewindow") closedWindow.restart()
            else if (event.name === "windowtitlev2") { if (!changedTitle.running) changedTitle.start() }
            else if (dockRoot.windowEvents.includes(event.name) && !changedWindows.running) changedWindows.start()
        }
    }
    Timer { id: changedWindows; interval: 50; onTriggered: { dockRoot.readWindows(); dockRoot.readActive() } }
    Timer { id: changedTitle; interval: 1000; onTriggered: { dockRoot.readWindows(); dockRoot.readActive() } }
    // After a close the list comes from a program that also knows the minimized windows. It starts
    // when the closing animation is over, and once more for a window that was minimized slowly.
    Timer { id: closedWindow; interval: 400; onTriggered: { dockRoot.readWindows(); dockRoot.readActive(); closedLater.restart() } }
    Timer { id: closedLater; interval: 1600; onTriggered: dockRoot.readWindows() }
    function readWindows() { if (_hyprClients.running) _hyprClients.again = true; else _hyprClients.running = true }
    function readActive() { if (_hyprActive.running) _hyprActive.again = true; else _hyprActive.running = true }

    property string focusedAddress:""
    property int activeClientPid:0
    property string activeAppId: ""
    property var  clientList:     []
    property string _clientsSignature: ""
    property bool fullscreenActive: false
    property var  cycleIndex:     ({})

    property bool   menuVisible:    false
    property real   menuX:          0
    property real   menuY:          0
    property string menuAppName:    ""
    property var menuEntry: null
    property string menuGroupKey:   ""
    property var    menuInstances:  []
    property string menuIconPath:   ""

    property var hiddenDestinations: ({})
    property var pinnedFiles: []

    property var pinnedApps: [
        { name: "Launchpad", cmd: "__launchpad__", icon: "", iconPath: "", autostart: false },
        { name: "Finder",   cmd: "quickintosh-finder",   icon: "system-file-manager", iconPath: "", autostart: false },
        { name: "Terminal", cmd: "kitty",      icon: "kitty",               iconPath: "", autostart: false },
        { name: "Browser",  cmd: "brave",      icon: "brave-browser",      iconPath: "", autostart: false },
        { name: "Settings", cmd: "__settings-app__", icon: "preferences-system", iconPath: "", autostart: false }
    ]

    property bool _stateLoaded: false
    property bool _launchpadSeeded: false

    onPinnedAppsChanged: {
        if (!dockRoot._stateLoaded) return
        dockRoot.saveState()
    }

    onPinnedFilesChanged: {
        if (!dockRoot._stateLoaded) return
        dockRoot.saveState()
    }

    function saveState() {
        _state.setText(JSON.stringify({ pinnedApps: dockRoot.pinnedApps, pinnedFiles: dockRoot.pinnedFiles, hiddenDestinations:dockRoot.hiddenDestinations, launchpadSeeded: true }))
    }

    function resolveIcon(appId) {
        return DockIcons.forAppId(appId)
    }

    function _isThemeName(s) {
        return !!s && s.charAt(0) !== "/" && s.indexOf("image://") !== 0
    }

    function pinnedIconFor(entry) {
        if (dockRoot.pinnedKey(entry) === "launchpad")
            return LayeredIcons.resolve("file://" + Quickshell.shellDir + "/assets/pngs/launchpad.png","launchpad")
        if (dockRoot.pinnedKey(entry) === "settings-app")
            return LayeredIcons.resolve("", "preferences-system", true)
        if (dockRoot._isThemeName(entry.icon)) {
            var byName = DockIcons.byName(entry.icon)
            if (byName !== "") return byName
        }
        var de = entry.cmd ? DesktopEntries.heuristicLookup(entry.cmd) : null
        var live = DockIcons.forApp(de)
        if (live !== "") return live
        if (entry.iconPath) return IconResolver.retheme(entry.iconPath)
        return IconResolver.generic()
    }

    function _findDesktopEntry(name) {
        var entries = DesktopEntries.applications.values
        var lower   = name.toLowerCase()
        for (var i = 0; i < entries.length; i++) {
            if (entries[i].name && entries[i].name.toLowerCase() === lower) return entries[i]
        }
        var firstWord = lower.split(/\s/)[0]
        for (var j = 0; j < entries.length; j++) {
            if (entries[j].name && entries[j].name.toLowerCase() === firstWord) return entries[j]
        }
        var seg = lower.split(/\s[—–-]\s/)[0].trim()
        for (var k = 0; k < entries.length; k++) {
            if (entries[k].name && entries[k].name.toLowerCase() === seg) return entries[k]
        }
        for (var m = 0; m < entries.length; m++) {
            if (entries[m].name && entries[m].name.toLowerCase().indexOf(firstWord) === 0) return entries[m]
        }
        return null
    }

    function resolveAppId(c) {
        if((c.title || c.initialTitle)==="Quickintosh Calculator")return "org.quickintosh.Calculator"
        const process=tahoeSurface.processIdentities[String(c.pid)];if(process)return process.key
        var cls    = c.cls          || ""
        var icls   = c.initialClass || ""
        var ititle = c.initialTitle || ""
        var clsLow = cls.toLowerCase()
        if (clsLow === "org.quickintosh.settings" ||
            (clsLow.indexOf("org.quickshell") === 0 &&
             ["Settings", I18n.tr("Réglages"), "Ajustes", "Configurações"].indexOf(c.title || ititle) !== -1)) return "settings-app"
        var electronLike = (clsLow === "electron" ||
                            icls.toLowerCase() === "electron" ||
                            clsLow.indexOf("electron") === 0)
        if (!electronLike)
            return icls !== "" ? icls : cls
        if (ititle && ititle !== "") {
            var entry = dockRoot._findDesktopEntry(ititle)
            if (entry && entry.name) return entry.name
            var seg = ititle.split(/\s[—–-]\s/)[0].trim()
            if (seg.length > 1) return seg
        }
        return cls
    }

    function resolveIconForClient(c) {
        const process=tahoeSurface.processIdentities[String(c.pid)]
        if(process?.icon){const resolved=DockIcons.byName(process.icon);if(resolved)return resolved}
        var clsLow  = (c.cls          || "").toLowerCase()
        var iclsLow = (c.initialClass || "").toLowerCase()
        var electronLike = (clsLow === "electron" || iclsLow === "electron" ||
                            clsLow.indexOf("electron") === 0)
        if (electronLike) {
            var ititle = (c.initialTitle || "").trim()
            if (ititle !== "") {
                var entry = dockRoot._findDesktopEntry(ititle)
                var fromEntry = DockIcons.forApp(entry)
                if (fromEntry !== "") return fromEntry
            }
        }
        var own = ({ "installer-app": "system-software-install", "settings-app": "preferences-system" })[resolveAppId(c).toLowerCase()]
        if (own) {
            var ownPath = DockIcons.byName(own)
            if (ownPath !== "") return ownPath
        }
        return resolveIcon(resolveAppId(c))
    }

    property var groupedClients: []
    property var groupOrder: []

    function stableOrder(previous, current) {
        return previous.filter(key => current.includes(key)).concat(current.filter(key => !previous.includes(key)))
    }

    function _rebuildGroupedClients() {
        var groups = {}
        var order  = []
        for (var i = 0; i < clientList.length; i++) {
            var c     = clientList[i]
            var appId = resolveAppId(c)
            var key   = appId.toLowerCase()
            if (!groups[key]) {
                groups[key] = {
                    key:         key,
                    displayName: tahoeSurface.processIdentities[String(c.pid)]?.name || appId,
                    iconPath:    resolveIconForClient(c),
                    instances:   []
                }
                order.push(key)
            }
            groups[key].instances.push({
                address: c.address,
                cls:     c.cls,
                title:   c.title,
                pid:     c.pid,
                ws:      c.ws,
                focusOrder:c.focusOrder, wsName:  c.wsName,
                w:       c.w,
                h:       c.h,
                pinned:  c.pinned,
                floating: c.floating
            })
        }
        order = stableOrder(dockRoot.groupOrder, order)
        dockRoot.groupOrder = order
        var result = []
        for (var j = 0; j < order.length; j++)
            result.push(groups[order[j]])
        if(JSON.stringify(dockRoot.groupedClients)!==JSON.stringify(result))dockRoot.groupedClients = result
    }

    CompositorQuery {
        id: _hyprClients
        queries: ["clients"]
        hiddenWindows: true
        command: (Quickshell.env("QUICKINTOSH_ISOLATED")==="1" ? ["@@query@@/bin/quickintosh-query","--dock"] : []).concat(["@@capturePython@@/bin/python3",Quickshell.shellDir+"/tahoedock/window_state.py","clients"])
        property bool again: false
        onFinished: text => dockRoot._parseClients(text)
        onExited: if (again) { again = false; Qt.callLater(dockRoot.readWindows) }
    }

    CompositorQuery {
        id: _hyprActive
        queries: ["activewindow"]
        command: (Quickshell.env("QUICKINTOSH_ISOLATED")==="1" ? ["@@query@@/bin/quickintosh-query","activewindow","-j"] : ["sh", "-c", "hyprctl activewindow -j 2>/dev/null"])
        property bool again: false
        onFinished: text => dockRoot._parseActiveWindow(text)
        onExited: if (again) { again = false; Qt.callLater(dockRoot.readActive) }
    }

    Process {
        id: _activeWsQuery
        property var pendingAddresses: []
        command: ["sh", "-c", "hyprctl activeworkspace -j 2>/dev/null"]
        stdout: StdioCollector { id: _activeWsOut }
        onExited: {
            try {
                var d    = JSON.parse(_activeWsOut.text)
                var wsId = d.id
                for (var i = 0; i < _activeWsQuery.pendingAddresses.length; i++) {
                    dockRoot.dispatchLua('hl.dsp.window.move({ workspace = ' + wsId + ', window = "address:' +
                                          _activeWsQuery.pendingAddresses[i] + '", follow = true })')
                }
            } catch (e) {}
        }
    }

    FileView {
        id: _state
        path: Quickshell.env("HOME") + "/.config/quickintosh/dock/dock-state.json"
        printErrors: false
        onLoaded: dockRoot.restoreState(text())
        onLoadFailed: dockRoot.restoreState("")
        onSaveFailed: error => console.warn("Dock: the pinned items were not saved:", FileViewError.toString(error))
    }

    function restoreState(text) {
        if (text !== "") {
            try {
                var data = JSON.parse(text)
                if (data.pinnedApps && data.pinnedApps.length > 0) dockRoot.pinnedApps = data.pinnedApps
                if (data.hiddenDestinations) dockRoot.hiddenDestinations=data.hiddenDestinations
                if (data.pinnedFiles) dockRoot.pinnedFiles = data.pinnedFiles
                dockRoot._launchpadSeeded = data.launchpadSeeded === true
            } catch (e) {
                console.warn("Dock: the pinned items could not be read:", e)
            }
        }
        var needSave = false
        if (text !== "" && !dockRoot._launchpadSeeded) {
            var has = dockRoot.pinnedApps.some(function(a) { return a.cmd === "__launchpad__" })
            if (!has) {
                dockRoot.pinnedApps = [{ name: "Launchpad", cmd: "__launchpad__", icon: "", iconPath: "", autostart: false }].concat(dockRoot.pinnedApps)
                needSave = true
            }
        }
        dockRoot._stateLoaded = true
        if (needSave) dockRoot.saveState()
    }

    Process {
        id: _dropStatCheck
        property string pendingPath: ""
        stdout: StdioCollector { id: _dropStatOut }
        onExited: {
            var isDir = _dropStatOut.text.trim() === "dir"
            dockRoot.pinFile(_dropStatCheck.pendingPath, isDir)
        }
    }

    // For what has no event: a new size, and the class that some applications set late.
    Timer {
        id: _pollTimer
        interval: 5000
        running:  true
        repeat:   true
        onTriggered: {
            _hyprClients.running = true
            _hyprActive.running  = true
        }
    }

    Component.onCompleted: {
        _hyprClients.running = true
        _hyprActive.running  = true
    }

    function _parseClients(json) {
        try {
            var data   = JSON.parse(json)
            tahoeSurface.identifyClients(data)
            var result = []
            for (var i = 0; i < data.length; i++) {
                var c = data[i]
                if(AppRegistry.lookup(c.class || c.initialClass)?.utility)continue
                if(/^(?:Quickintosh|Quickintosh) Quick Look(?: —|$)/.test(String(c.title || c.initialTitle || "")))continue
                if (!c.class || c.class === "") continue
                result.push({
                    cls:          c.class,
                    initialClass: c.initialClass || "",
                    title:        c.title        || "",
                    initialTitle: c.initialTitle || "",
                    address:      c.address,
                    pid:          c.pid,
                    ws:           c.workspace ? c.workspace.id   : -1,
                    focusOrder: c.focusHistoryID ?? 999999, wsName:       c.workspace ? c.workspace.name : "",
                    w:            c.size ? c.size[0] : 0,
                    h:            c.size ? c.size[1] : 0,
                    floating:     c.floating === true,
                    pinned:       c.pinned === true
                })
            }
            var signature = JSON.stringify(result)
            if (signature === dockRoot._clientsSignature) return
            dockRoot._clientsSignature = signature
            dockRoot.clientList = result
            dockRoot._rebuildGroupedClients()
        } catch (e) {}
    }

    function _parseActiveWindow(json) {
        try {
            var d = JSON.parse(json)
            dockRoot.focusedAddress=d.address || ""
            dockRoot.activeClientPid=Number(d.pid) || 0
            dockRoot.activeAppId=dockRoot.resolveAppId({pid:d.pid,cls:d.class,initialClass:d.initialClass,title:d.title,initialTitle:d.initialTitle}).toLowerCase()
            var wasFullscreen = dockRoot.fullscreenActive
            dockRoot.fullscreenActive = (d.fullscreen === 1 || d.fullscreen === 2)
            if (!wasFullscreen && dockRoot.fullscreenActive)
                dockRoot.closeContextMenu()
            if (dockRoot.fullscreenActive && ShellConfig.options.dockAppearance.hoverToReveal)
                _fullscreenMenuClose.restart()
        } catch (e) {
            dockRoot.fullscreenActive = false
        }
    }

    function dispatchLua(expr) {
        Hyprland.dispatch(expr)
    }

    function focusWindow(address) {if(address)tahoeSurface.focusWindow(address)}

    function cycleWindow(groupKey, instances) {
        if (!instances || instances.length === 0) return
        var idx  = (dockRoot.cycleIndex[groupKey] || 0) % instances.length
        var inst = instances[idx]
        // Focus the owning workspace; never relocate scratchpad windows.
        if(inst.wsName && inst.wsName.indexOf("special:hidden_")===0 && dockRoot.hiddenDestinations[inst.address]) {
            const home=dockRoot.hiddenDestinations[inst.address]
            dockRoot.dispatchLua('hl.dsp.window.move({workspace='+home+',window="address:'+inst.address+'",follow=false})')
        }
        tahoeSurface.focusWindow(inst.address)
        var ci = dockRoot.cycleIndex
        ci[groupKey] = (idx + 1) % instances.length
        dockRoot.cycleIndex = ci
    }

    function launchDetached(cmd) {
        if (!cmd || cmd === "") return
        dockRoot.dispatchLua('hl.dsp.exec_cmd("' + cmd.replace(/"/g, '\\"') + '")')
    }

    function pinnedKey(entry) { return AppIdentity.pinnedKey(entry) }

    function pinnedGroupInstances(entry) {
        if (!entry) return []
        var cmd    = dockRoot.pinnedKey(entry)
        var result = []
        for (var i = 0; i < clientList.length; i++) {
            var c     = clientList[i]
            var appId = resolveAppId(c).toLowerCase()
            if (cmd !== "" && AppIdentity.same(appId,cmd))
                result.push({ address: c.address, cls: c.cls, title: c.title, pid: c.pid, ws: c.ws, focusOrder:c.focusOrder, wsName: c.wsName, w: c.w, h: c.h, pinned: c.pinned, floating: c.floating })
        }
        return result
    }

    // An auto-hiding Dock does not keep a menu open over a fullscreen window.
    Timer {
        id: _fullscreenMenuClose
        interval: 800
        onTriggered: dockRoot.closeContextMenu()
    }

    function openContextMenu(x, y, appName, groupKey, instances, iconPath) {
        dockRoot.menuAppName    = appName
        dockRoot.menuGroupKey   = groupKey
        dockRoot.menuInstances  = instances
        dockRoot.menuIconPath   = iconPath
        dockRoot.menuX          = x
        dockRoot.menuY          = y
        dockRoot.menuVisible    = true
        _fullscreenMenuClose.stop()
    }

    function closeContextMenu() { dockRoot.menuVisible = false }

    function toggleKeepInDock() {
        var key  = dockRoot.menuGroupKey
        var list = dockRoot.pinnedApps.slice()
        var idx  = -1
        for (var i = 0; i < list.length; i++) {
            if (dockRoot.pinnedKey(list[i]) === key) { idx = i; break }
        }
        if (idx >= 0) {
            list.splice(idx, 1)
        } else {
            var de = DesktopEntries.heuristicLookup(key)
            var themeName = (de && dockRoot._isThemeName(de.icon)) ? de.icon : ""
            list.push({ name: dockRoot.menuAppName, cmd: key, icon: themeName, iconPath: dockRoot.menuIconPath, autostart: false })
        }
        dockRoot.pinnedApps = list
    }

    Process {
        id: _loginItems
        command: ["sh", "-c", 'm="$XDG_RUNTIME_DIR/quickintosh-login-items-$HYPRLAND_INSTANCE_SIGNATURE"; [ -n "$HYPRLAND_INSTANCE_SIGNATURE" ] && [ ! -e "$m" ] && : > "$m"']
        onExited: code => { if (code === 0) for (const entry of dockRoot.pinnedApps) if (entry.autostart && !dockRoot.pinnedGroupInstances(entry).length) tahoeSurface.launchApplication(entry) }
    }
    // The first client inventory tells which of them are already open.
    Timer { interval: 2500; running: dockRoot._stateLoaded; onTriggered: _loginItems.running = true }

    function toggleAutostart() {
        var key  = dockRoot.menuGroupKey
        var list = dockRoot.pinnedApps.slice()
        for (var i = 0; i < list.length; i++) {
            if (dockRoot.pinnedKey(list[i]) === key) {
                var entry = list[i]
                list[i] = { name: entry.name, cmd: entry.cmd, icon: entry.icon, iconPath: entry.iconPath, autostart: !entry.autostart }
                dockRoot.pinnedApps = list
                return
            }
        }
    }

    function pinFile(path, isDir) {
        if (!path || path === "") return
        var list = dockRoot.pinnedFiles.slice()
        for (var i = 0; i < list.length; i++) {
            if (list[i].path === path) return
        }
        list.push({ path: path, isDir: isDir })
        dockRoot.pinnedFiles = list
    }

    function unpinFile(path) {
        var list = dockRoot.pinnedFiles.slice()
        for (var i = 0; i < list.length; i++) {
            if (list[i].path === path) { list.splice(i, 1); break }
        }
        dockRoot.pinnedFiles = list
    }

    function reorderPinnedApps(fromIndex, toIndex) {
        if (fromIndex === toIndex || fromIndex < 0 || toIndex < 0) return
        var list = dockRoot.pinnedApps.slice()
        if (fromIndex >= list.length || toIndex >= list.length) return
        var moved = list.splice(fromIndex, 1)[0]
        list.splice(toIndex, 0, moved)
        dockRoot.pinnedApps = list
    }

    function pinDroppedPath(path) {
        if (!path || path === "") return
        _dropStatCheck.pendingPath = path
        _dropStatCheck.command = ["sh", "-c", 'test -d "$1" && echo dir || echo file', "_", path]
        _dropStatCheck.running = true
    }

    function fileIconPath(entry) {
        if (entry.isDir) return IconResolver.forFolder()
        return IconResolver.forFile(entry.path.split("/").pop())
    }

    function emptyTrash() {
        tahoeSurface.requestEmptyTrash()
    }

    function hiddenWorkspaceName(groupKey) {
        return "hidden_" + groupKey.replace(/[^a-z0-9]/gi, "")
    }

    function hideWindows() {
        const destinations=Object.assign({},dockRoot.hiddenDestinations)
        for(const inst of dockRoot.menuInstances)if(inst.ws>0)destinations[inst.address]=inst.ws
        dockRoot.hiddenDestinations=destinations;dockRoot.saveState()

        var wsName = "special:" + dockRoot.hiddenWorkspaceName(dockRoot.menuGroupKey)
        for (var i = 0; i < dockRoot.menuInstances.length; i++)
            dockRoot.dispatchLua('hl.dsp.window.move({ workspace = "' + wsName + '", window = "address:' +
                                  dockRoot.menuInstances[i].address + '", follow = false })')
    }

    function unhideWindows() {
        var addrs = []
        for (const inst of dockRoot.menuInstances) {
            if(inst.address.indexOf('shell-minimized:')===0)
                Quickshell.execDetached(["@@capturePython@@/bin/python3",Quickshell.shellDir+'/tahoedock/window_state.py','restore-hidden',inst.address])
            else if(inst.address.indexOf('finder-minimized:')===0)
                Quickshell.execDetached(["@@capturePython@@/bin/python3",Quickshell.shellDir+'/tahoedock/finder_windows.py','restore-hidden',inst.address])
            else addrs.push(inst.address)
        }
        if(addrs.length){_activeWsQuery.pendingAddresses=addrs;_activeWsQuery.running=true}
    }

    function quitWindows() {
        for (const inst of dockRoot.menuInstances) {
            if(inst.address.indexOf('shell-minimized:')===0)
                Quickshell.execDetached(["@@capturePython@@/bin/python3",Quickshell.shellDir+'/tahoedock/window_state.py','close-hidden',inst.address])
            else if(inst.address.indexOf('finder-minimized:')===0)
                Quickshell.execDetached(["@@capturePython@@/bin/python3",Quickshell.shellDir+'/tahoedock/finder_windows.py','close-hidden',inst.address])
            else dockRoot.dispatchLua('hl.dsp.window.close({window='+JSON.stringify('address:'+inst.address)+'})')
        }
    }

    property var floatedForDesktops: ({})
    function setWindow(address, what, enabled) {
        dockRoot.dispatchLua('hl.dsp.window.' + what + '({ action = "' + (enabled ? 'enable' : 'disable') + '", window = "address:' + address + '" })')
    }
    function assignAllDesktops() {
        for (const inst of dockRoot.menuInstances.filter(w => !w.pinned && /^0x/.test(w.address))) {
            if (!inst.floating) dockRoot.floatedForDesktops[inst.address] = true
            dockRoot.setWindow(inst.address, 'float', true)
            dockRoot.setWindow(inst.address, 'pin', true)
        }
    }
    function assignThisDesktop() {
        for (const inst of dockRoot.menuInstances.filter(w => w.pinned)) {
            dockRoot.setWindow(inst.address, 'pin', false)
            if (dockRoot.floatedForDesktops[inst.address]) dockRoot.setWindow(inst.address, 'float', false)
            delete dockRoot.floatedForDesktops[inst.address]
        }
    }

    TahoeDockSurface {id:tahoeSurface;controller:dockRoot}

    DockMenu {controller:dockRoot;surface:tahoeSurface}
}
