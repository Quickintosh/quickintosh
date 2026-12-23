import qs.services as RenderPolicy
import qs.components
import qs.tahoedock
import QtQuick
import "../../tahoedock/AppIdentity.js" as AppIdentity
import QtQuick.Layouts
import QtQuick.Effects
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import Quickshell.Io
import qs.services
import qs.components.glass

Scope {
    id: dockRoot
    // A click immediately after the animation must see the new workspace.
    Connections { target: WindowManager; function onWindowStateChanged() { refreshMinimized.restart() } }
    Timer {
        id: refreshMinimized
        interval: 40
        onTriggered: {
            if (_hyprClients.running) restart()
            else _hyprClients.running = true
        }
    }

    readonly property int  baseIconSize: Math.round(ShellConfig.options.dockAppearance.iconSize * ShellConfig.options.dockAppearance.iconScale)
    readonly property int  dockPadH:     14
    readonly property int  dockPadV:     10
    readonly property int  dockHeight:   baseIconSize + dockPadV * 2 + 12
    readonly property int  dockRadius:   20
    readonly property int  iconSpacing:  8
    readonly property real magScale1:    ShellConfig.options.dockAppearance.magnificationEnabled ? ShellConfig.options.dockAppearance.magnification : 1.0
    readonly property real magScale2:    ShellConfig.options.dockAppearance.magnificationEnabled ? (1.0 + (ShellConfig.options.dockAppearance.magnification - 1.0) * 0.5) : 1.0
    readonly property real magScale3:    ShellConfig.options.dockAppearance.magnificationEnabled ? (1.0 + (ShellConfig.options.dockAppearance.magnification - 1.0) * 0.16) : 1.0
    readonly property int  hoverRegionH: 4

    property string focusedAddress:""
    property int activeClientPid:0
    property string activeAppId: ""
    property bool pinned:         !ShellConfig.options.dockAppearance.hoverToReveal
    property var  clientList:     []
    property string _clientsSignature: ""
    property bool fullscreenActive: false
    property var  cycleIndex:     ({})
    property string tooltipText:    ""
    property real   tooltipCenterX: 0
    property bool   tooltipVisible: false

    property bool   menuVisible:    false
    property string menuMode:       "app"
    property real   menuX:          0
    property real   menuY:          0
    property string menuAppName:    ""
    property var menuEntry: null
    property string menuGroupKey:   ""
    property bool   menuIsPinned:   false
    property var    menuInstances:  []
    property string menuIconPath:   ""

    property bool   submenuVisible: false
    property string submenuKind:    ""
    property real   submenuX:       0
    property real   submenuY:       0

    property int  dragListId:       0
    property int  dragFromIndex:    -1
    property int  dragToIndex:      -1
    property bool reorderDragActive: false

    property var hiddenDestinations: ({})
    property var pinnedFiles: []

    property var pinnedApps: [
        { name: "Launchpad", cmd: "__launchpad__", icon: "", iconPath: "", autostart: false },
        { name: "Finder",   cmd: "quickintosh-finder",   icon: "system-file-manager", iconPath: "", autostart: false },
        { name: "Terminal", cmd: "kitty",      icon: "kitty",               iconPath: "", autostart: false },
        { name: "Browser",  cmd: "brave",      icon: "brave-browser",      iconPath: "", autostart: false },
        { name: "Settings", cmd: "__settings-app__", icon: "preferences-system", iconPath: "", autostart: false }
    ]

    readonly property string _stateDir:  "$HOME/.config/quickintosh/dock"
    readonly property string _statePath: dockRoot._stateDir + "/dock-state.json"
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
        var data    = JSON.stringify({ pinnedApps: dockRoot.pinnedApps, pinnedFiles: dockRoot.pinnedFiles, hiddenDestinations:dockRoot.hiddenDestinations, launchpadSeeded: true })
        var escaped = data.replace(/'/g, "'\\''")
        _stateSave.command = ["sh", "-c",
            "mkdir -p " + dockRoot._stateDir + " && printf '%s' '" + escaped + "' > " + dockRoot._statePath]
        _stateSave.running = true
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
        onFinished: text => dockRoot._parseClients(text)
    }

    CompositorQuery {
        id: _hyprActive
        queries: ["activewindow"]
        command: (Quickshell.env("QUICKINTOSH_ISOLATED")==="1" ? ["@@query@@/bin/quickintosh-query","activewindow","-j"] : ["sh", "-c", "hyprctl activewindow -j 2>/dev/null"])
        onFinished: text => dockRoot._parseActiveWindow(text)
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

    Process {
        id: _clipCopy
        command: ["wl-copy", ""]
    }

    Process {
        id: _autostartWrite
        command: ["true"]
    }

    Process {
        id: _stateSave
        command: ["true"]
    }

    Process {
        id: _stateLoad
        command: ["sh", "-c", "cat " + dockRoot._statePath + " 2>/dev/null"]
        stdout: StdioCollector { id: _stateLoadOut }
        onExited: {
            var text = _stateLoadOut.text.trim()
            if (text !== "") {
                try {
                    var data = JSON.parse(text)
                    if (data.pinnedApps && data.pinnedApps.length > 0) dockRoot.pinnedApps = data.pinnedApps
                    if (data.hiddenDestinations) dockRoot.hiddenDestinations=data.hiddenDestinations
                    if (data.pinnedFiles) dockRoot.pinnedFiles = data.pinnedFiles
                    dockRoot._launchpadSeeded = data.launchpadSeeded === true
                } catch (e) {}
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

    Process {
        id: _trashEmpty
        command: ["sh", "-c", "gio trash --empty 2>/dev/null"]
    }

    Timer {
        id: _pollTimer
        interval: 1500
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
        _stateLoad.running   = true
        if (!dockRoot.pinned) _hideTimer.restart()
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
            if (!dockRoot.pinned && dockRoot.fullscreenActive)
                _hideTimer.restart()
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

    function launchSettingsApp() {
        SettingsLauncher.open("")
    }

    function pinnedKey(entry) {
        const channel=AppIdentity.discordKey(entry.cmd) || AppIdentity.discordKey(entry.name);if(channel)return channel
        var cmd = entry.cmd ? entry.cmd.toLowerCase() : ""
        if (cmd === "__settings-app__" || (cmd === "" && entry.name === "Settings")) return "settings-app"
        if (cmd === "__launchpad__") return "launchpad"
        return cmd === "quickintosh-finder" ? "org.gnome.nautilus" : cmd === "quickintosh-app-store" ? "io.github.kolunmi.bazaar" : cmd
    }

    function pinnedGroupInstances(entry) {
        if (!entry) return []
        var cmd    = dockRoot.pinnedKey(entry)
        var result = []
        for (var i = 0; i < clientList.length; i++) {
            var c     = clientList[i]
            var appId = resolveAppId(c).toLowerCase()
            if (cmd !== "" && AppIdentity.same(appId,cmd))
                result.push({ address: c.address, title: c.title, pid: c.pid, ws: c.ws, focusOrder:c.focusOrder, wsName: c.wsName, w: c.w, h: c.h, pinned: c.pinned, floating: c.floating })
        }
        return result
    }

    property bool _dockReveal: true
    property bool hoverActive: false

    onPinnedChanged: {
        if (!dockRoot.pinned && !dockRoot.hoverActive) {
            _hideTimer.restart()
        } else if (dockRoot.pinned) {
            _hideTimer.stop()
            dockRoot._dockReveal = true
        }
    }

    Timer {
        id: _hideTimer
        interval: 800
        repeat:   false
        onTriggered: {
            if (!dockRoot.pinned) {
                dockRoot._dockReveal = false
                dockRoot.closeContextMenu()
            }
        }
    }

    function openContextMenu(x, y, appName, groupKey, isPinned, instances, iconPath, mode) {
        dockRoot.menuAppName    = appName
        dockRoot.menuGroupKey   = groupKey
        dockRoot.menuIsPinned   = isPinned
        dockRoot.menuInstances  = instances
        dockRoot.menuIconPath   = iconPath
        dockRoot.menuMode       = mode ? mode : "app"
        dockRoot.menuX          = x
        dockRoot.menuY          = y
        dockRoot.menuVisible    = true
        dockRoot.submenuVisible = false
        if (!dockRoot.pinned) {
            _hideTimer.stop()
            dockRoot._dockReveal = true
        }
    }

    function closeContextMenu() {
        dockRoot.menuVisible    = false
        dockRoot.submenuVisible = false
        if (!dockRoot.pinned && !dockRoot.hoverActive)
            _hideTimer.restart()
    }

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

    function reorderPinnedFiles(fromIndex, toIndex) {
        if (fromIndex === toIndex || fromIndex < 0 || toIndex < 0) return
        var list = dockRoot.pinnedFiles.slice()
        if (fromIndex >= list.length || toIndex >= list.length) return
        var moved = list.splice(fromIndex, 1)[0]
        list.splice(toIndex, 0, moved)
        dockRoot.pinnedFiles = list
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

    function copyCommand() {
        if (dockRoot.menuGroupKey === "") return
        _clipCopy.command = ["wl-copy", dockRoot.menuGroupKey]
        _clipCopy.running = true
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

    component DockIcon: Item {
        id: iconItem

        property string appName:       ""
        property string appCmd:        ""
        property string appIconPath:   ""
        property int    instanceCount: 0
        property int    iconIndex:     0
        property int    totalIcons:    1
        property bool   dockHovered:   false
        property real   mouseXInDock:  0
        property Item   tooltipTarget: null
        property Item   menuTarget:    null
        property string groupKey:      ""
        property bool   isPinnedApp:   false
        property var    instances:     []
        property string menuMode:      "app"
        property real   menuYOffset:   0
        property bool   reorderable:   false
        property int    orderIndex:    -1
        property int    dragGroupId:   0
        property int    maxOrderIndex: 0

        readonly property int _visualShiftSlots: {
            if (!iconItem.reorderable || dockRoot.dragListId !== iconItem.dragGroupId || dockRoot.dragFromIndex < 0)
                return 0
            var from = dockRoot.dragFromIndex
            var to   = dockRoot.dragToIndex
            var idx  = iconItem.orderIndex
            if (idx === from) return to - from
            if (from < to && idx > from && idx <= to) return -1
            if (from > to && idx >= to && idx < from) return 1
            return 0
        }

        transform: Translate {
            x: iconItem._visualShiftSlots * (dockRoot.baseIconSize + dockRoot.iconSpacing)
        }

        z: (iconItem.reorderable && dockRoot.dragListId === iconItem.dragGroupId &&
            dockRoot.dragFromIndex === iconItem.orderIndex && dockRoot.dragFromIndex >= 0) ? 100 : 0

        signal clicked()
        signal reorderRequested(int fromIndex, int toIndex)

        readonly property real iconCenterX: x + dockRoot.baseIconSize / 2
        readonly property real slotWidth:   dockRoot.baseIconSize + dockRoot.iconSpacing
        readonly property real distSlots: {
            if (!dockHovered) return 999
            return Math.abs(mouseXInDock - iconCenterX) / slotWidth
        }
        readonly property real magFactor: {
            if (dockRoot.reorderDragActive) return 1.0
            if (!dockHovered) return 1.0
            var d       = distSlots
            var maxDist = 2.6
            if (d >= maxDist) return 1.0
            var t       = d / maxDist
            var falloff = (Math.cos(t * Math.PI) + 1) / 2
            return 1.0 + falloff * (dockRoot.magScale1 - 1.0)
        }

        width:  dockRoot.baseIconSize * magFactor
        height: dockRoot.baseIconSize + 14

        Behavior on width {
            NumberAnimation { duration:RenderPolicy.ShellMotion.duration(90); easing.type: Easing.OutQuad }
        }

        Behavior on x {
            enabled: !_iconMa.pressed
            NumberAnimation { duration:RenderPolicy.ShellMotion.duration(220); easing.type: Easing.OutCubic }
        }

        Item {
            id: _iconContainer
            anchors {
                bottom:           parent.bottom
                bottomMargin:     12 + (iconItem.magFactor - 1) * 34
                horizontalCenter: parent.horizontalCenter
            }
            width:           dockRoot.baseIconSize
            height:          dockRoot.baseIconSize
            transformOrigin: Item.Bottom
            scale:           iconItem.magFactor

            Behavior on anchors.bottomMargin {
                NumberAnimation { duration:RenderPolicy.ShellMotion.duration(90); easing.type: Easing.OutQuad }
            }

            Behavior on scale {
                NumberAnimation { duration:RenderPolicy.ShellMotion.duration(90); easing.type: Easing.OutQuad }
            }

            Image {
                id: _iconImg
                anchors.fill:    parent
                anchors.margins: -ShellConfig.options.dockAppearance.iconOverflow
                source:          LayeredIcons.resolve(iconItem.appIconPath,iconItem.groupKey || iconItem.appName,true)
                fillMode:        Image.PreserveAspectFit
                sourceSize:      Qt.size(256, 256)
                smooth:          true
                mipmap:          true
                antialiasing:    true
                visible:         status === Image.Ready && source !== ""
                layer.enabled:false
                layer.effect:IconTreatment{}
            }

            Rectangle {
                anchors.fill:    parent
                anchors.margins: 2
                radius:          14
                visible:         !_iconImg.visible
                color: {
                    var pal = ["#FF6B6B","#FF9F43","#FECA57","#48DBFB",
                               "#1DD1A1","#54A0FF","#5F27CD","#FF9FF3","#00D2D3","#C8D6E5"]
                    var idx = 0
                    for (var i = 0; i < iconItem.appName.length; i++)
                        idx = (idx + iconItem.appName.charCodeAt(i)) % pal.length
                    return pal[idx]
                }
                Text {
                    anchors.centerIn: parent
                    text:             iconItem.appName.length > 0
                                      ? iconItem.appName[0].toUpperCase() : "?"
                    color: Theme.ink(parent, false)
                    font.pixelSize:   22
                    font.weight:      Font.Bold
                    renderType:       Text.NativeRendering
                }
            }

            Rectangle {
                anchors.fill:    parent
                anchors.margins: 2
                radius:          14
                color:           "#28ffffff"
                visible:         _iconMa.containsMouse
            }

            MouseArea {
                id: _iconMa
                property bool _dragArmed: false
                anchors.fill:    parent
                hoverEnabled:    true
                cursorShape:     Qt.PointingHandCursor
                acceptedButtons: Qt.LeftButton
                property real _pressLocalX:    0
                property int  _dragStartIndex: -1
                property real _appliedOffsetPx: 0
                onClicked: iconItem.clicked()
                onPressed: function(mouse) {
                    _dragArmed       = false
                    _pressLocalX     = mouse.x
                    _dragStartIndex  = iconItem.orderIndex
                    _appliedOffsetPx = 0
                }
                onCanceled: {
                    _dragArmed = false
                    dockRoot.reorderDragActive = false
                    dockRoot.dragListId        = 0
                    dockRoot.dragFromIndex     = -1
                    dockRoot.dragToIndex       = -1
                }
                onPositionChanged: function(mouse) {
                    if (!iconItem.reorderable || !pressed) return
                    if (!_dragArmed) {
                        if (Math.abs(mouse.x - _pressLocalX) < 6) return
                        _dragArmed = true
                        dockRoot.reorderDragActive = true
                        dockRoot.dragListId        = iconItem.dragGroupId
                        dockRoot.dragFromIndex      = _dragStartIndex
                        dockRoot.dragToIndex        = _dragStartIndex
                    }
                    var correctedX  = mouse.x + _appliedOffsetPx
                    var deltaX      = correctedX - _pressLocalX
                    var rawSlots    = deltaX / iconItem.slotWidth
                    var currentSlots = dockRoot.dragToIndex - _dragStartIndex
                    var margin      = 0.18
                    var newSlots    = currentSlots
                    if (rawSlots > currentSlots + 0.5 + margin || rawSlots < currentSlots - 0.5 - margin)
                        newSlots = Math.round(rawSlots)
                    var rawTarget  = _dragStartIndex + newSlots
                    var clamped    = Math.max(0, Math.min(rawTarget, iconItem.maxOrderIndex))
                    dockRoot.dragToIndex = clamped
                    _appliedOffsetPx = (clamped - _dragStartIndex) * iconItem.slotWidth
                }
                onReleased: function(mouse) {
                    var doReorder = _dragArmed && iconItem.reorderable && dockRoot.dragToIndex !== _dragStartIndex
                    var fromIdx   = _dragStartIndex
                    var toIdx     = dockRoot.dragToIndex
                    var groupId   = iconItem.dragGroupId
                    _dragArmed = false
                    dockRoot.reorderDragActive = false
                    dockRoot.dragListId        = 0
                    dockRoot.dragFromIndex     = -1
                    dockRoot.dragToIndex       = -1
                    if (doReorder) {
                        Qt.callLater(function() {
                            if (groupId === 1) dockRoot.reorderPinnedApps(fromIdx, toIdx)
                            else if (groupId === 2) dockRoot.reorderPinnedFiles(fromIdx, toIdx)
                        })
                    }
                }
                onContainsMouseChanged: {
                    if (containsMouse) {
                        _tipDelay.restart()
                    } else {
                        _tipDelay.stop()
                        dockRoot.tooltipVisible = false
                    }
                }
            }

            MouseArea {
                id: _iconMaRight
                anchors.fill:    parent
                acceptedButtons: Qt.RightButton
                cursorShape:     Qt.PointingHandCursor
                onClicked: {
                    var pt = iconItem.mapToItem(null, iconItem.width / 2, 0)
                    dockRoot.openContextMenu(pt.x, pt.y + iconItem.menuYOffset, iconItem.appName, iconItem.groupKey,
                                              iconItem.isPinnedApp, iconItem.instances, iconItem.appIconPath,
                                              iconItem.menuMode)
                }
            }

            Timer {
                id: _tipDelay
                interval: 500
                repeat:   false
                onTriggered: {
                    if (iconItem.tooltipTarget) {
                        var pt = iconItem.mapToItem(iconItem.tooltipTarget,
                                                    iconItem.width / 2, 0)
                        dockRoot.tooltipCenterX = pt.x
                    }
                    dockRoot.tooltipText = iconItem.instanceCount > 1
                        ? iconItem.appName + "  (" + iconItem.instanceCount + ")"
                        : iconItem.appName
                    dockRoot.tooltipVisible = true
                }
            }
        }

        Row {
            anchors {
                bottom:           parent.bottom
                horizontalCenter: parent.horizontalCenter
                bottomMargin:     1
            }
            spacing: 3
            visible: iconItem.instanceCount > 0
            Repeater {
                model: Math.min(iconItem.instanceCount, 4)
                delegate: Rectangle {
                    width: 5; height: 5; radius: 2.5
                    color: Theme.pick(Theme.textPrimary, "#e8e8e8"); opacity: 0.88
                }
            }
        }
    }
}
