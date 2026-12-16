    property bool opened: false
    // The panel takes the keyboard, so it only exists once a tap became a hold.
    property bool shown: false
    property var apps: []
    property int index: 0
    property var mru: []
    property string pending: ""
    readonly property bool titled: root.apps.some(entry => entry.caption !== entry.name)

    function normalize(address) {
        const value = String(address || "").toLowerCase()
        return value === "" || value.startsWith("0x") ? value : "0x" + value
    }

    function hyprFor(handle) {
        return Hyprland.toplevels.values.find(item => item.wayland === handle) || null
    }

    function track() {
        const active = ToplevelManager.activeToplevel
        if (active) root.mru = [active].concat(root.mru.filter(item => item && item !== active)).slice(0, 80)
    }

    // One entry per window: last used first, minimized ones after the visible.
    function build() {
        // Windows older than this shell are only ordered by the compositor.
        const used = handle => root.hyprFor(handle)?.lastIpcObject?.focusHistoryID ?? 999999
        const all = Array.from(ToplevelManager.toplevels.values).sort((a, b) => used(a) - used(b))
        const active = ToplevelManager.activeToplevel
        const order = Array.from(new Set([active].concat(root.mru, all))).filter(item => item && all.includes(item))
        const list = []
        for (const handle of order) {
            const native = root.hyprFor(handle)
            const ipc = native?.lastIpcObject || {}
            const game = [handle.appId, ipc.class, ipc.initialClass].find(id => /^steam_app_\d+$/i.test(id || ""))
            const process = AppRegistry.clients[String(ipc.pid)]
            const studio = [handle.appId, ipc.class, ipc.initialClass].find(id => Dock.DockIcons.isStudio(id))
            const cls = game || studio || handle.appId || ipc.class || ""
            if (cls === "") continue
            const steam = !!game || /^steam_app_/i.test(process?.key || "")
            const entry = (game && root.appCatalog[game.toLowerCase()]) || process || AppRegistry.lookup(cls)
            const fallback = (steam && Dock.DockIcons.byName("steam")) || IconResolver.generic()
            list.push({
                cls: cls,
                name: studio && !game ? "Roblox Studio" : entry?.name || cls,
                title: handle.title || "",
                entry: entry,
                fallback: fallback,
                rank: WindowManager.rank(ipc.workspace?.name),
                handle: handle,
                addr: root.normalize(native?.address)
            })
        }
        list.sort((a, b) => a.rank && b.rank ? b.rank - a.rank : Number(!!a.rank) - Number(!!b.rank))
        // The title only helps when the icon and name are not enough.
        for (const item of list)
            item.caption = item.title && list.some(other => other !== item && other.cls === item.cls) ? item.title : item.name
        return list
    }

    function step(direction) {
        const forward = direction >= 0
        if (!root.opened) {
            const list = root.build()
            if (list.length === 0) return
            root.pending = ""
            root.apps = list
            const active = ToplevelManager.activeToplevel
            root.index = active && list[0].handle === active ? 0 : forward ? -1 : list.length
            root.opened = true
            revealTimer.restart()
        }
        const count = root.apps.length
        root.index = (root.index + (forward ? 1 : count - 1)) % count
        idleTimer.restart()
    }

    function cancel() {
        idleTimer.stop()
        revealTimer.stop()
        root.opened = false
        root.shown = false
    }

    function commit() {
        if (!root.opened) return
        const target = root.apps[root.index], grabbed = root.shown
        root.cancel()
        if (!target) return
        if (target.addr === "") { target.handle?.activate(); return }
        if (!grabbed) { root.activate(target.addr); return }
        root.pending = target.addr
        settleTimer.restart()
        expiryTimer.restart()
    }

    function activate(address) {
        if (StageManagerState.selectAddress(address)) return
        const value = JSON.stringify(address), selector = JSON.stringify("address:" + address)
        // The plain dispatches serve a compositor still running an older policy.
        Quickshell.execDetached(["hyprctl", "eval",
            "local wm=hl._quickintoshWM;if wm and wm.activate then wm.activate(" + value + ") else " +
            "hl.dispatch(hl.dsp.focus({window=" + selector + "}));" +
            "hl.dispatch(hl.dsp.window.alter_zorder({mode=\"top\",window=" + selector + "})) end"])
    }

    // Hyprland refuses window focus while a layer holds the keyboard exclusively,
    // and hands it to the previous window when that layer closes. Go after that.
    function layerClosed(namespace) {
        if (namespace !== "quickshell:switcher" || root.pending === "") return
        const address = root.pending
        root.pending = ""
        settleTimer.stop()
        root.activate(address)
    }

    function activeChanged() {
        root.track()
        // Once the switch was attempted, a newer choice by the user wins.
        if (!settleTimer.running) root.pending = ""
    }

    Timer { id: revealTimer; interval: 100; onTriggered: root.shown = root.opened }
    // The panel may close before the compositor ever mapped it: no event then.
    Timer { id: settleTimer; interval: 150; onTriggered: if (root.pending !== "") root.activate(root.pending) }
    Timer { id: expiryTimer; interval: 1500; onTriggered: root.pending = "" }

    Timer {
        id: idleTimer
        interval: 6000
        onTriggered: root.commit()
    }

    Connections {
        target: ToplevelManager
        function onActiveToplevelChanged() { root.activeChanged() }
    }

    Connections {
        target: Hyprland
        function onRawEvent(event) { if (event.name === "closelayer") root.layerClosed(event.data) }
    }

    IpcHandler {
        target: "switcher"
        function next(): void { root.step(1) }
        function prev(): void { root.step(-1) }
        function commit(): void { root.commit() }
        function cancel(): void { root.cancel() }
    }

    Component.onCompleted: root.track()

    GlobalShortcut {
        name: "switcher-next"
        description: I18n.tr("Next application")
        onPressed: root.step(1)
    }

    GlobalShortcut {
        name: "switcher-prev"
        description: I18n.tr("Previous application")
        onPressed: root.step(-1)
    }

    // The compositor reports the modifier going up, whoever has the keyboard.
    GlobalShortcut {
        name: "switcher-release"
        onPressed: root.commit()
        onReleased: root.commit()
    }
