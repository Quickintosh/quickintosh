pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import qs.services
import qs.components.glass
import "../workspaceoverview/OverviewModel.js" as Model

// Shared by the Control Center button and the full-screen overview.
Singleton {
    id: root
    property bool opened: false
    property var reserved: []
    // Hyprland discards empty workspaces. Keep explicit additions across shell reloads.
    FileView {
        id: session
        path: Quickshell.env("XDG_RUNTIME_DIR") + "/quickintosh-desktops-" + Quickshell.env("HYPRLAND_INSTANCE_SIGNATURE")
        printErrors: false
        onLoaded: {
            try {
                const ids = JSON.parse(text())
                if (Array.isArray(ids)) root.reserved = ids.filter(id => Number.isSafeInteger(id) && id > 0)
            } catch (_) { root.reserved = [] }
        }
    }
    function reserve(ids) {
        reserved = ids
        session.setText(JSON.stringify(ids))
    }
    readonly property int transitionMs: ShellMotion.duration(320)
    function addDesktop(address) {
        const id = Model.freeNumber(desktops.concat(Hyprland.workspaces.values))
        reserve(reserved.concat([id]))
        if (address) moveWindow(address, id)
        return String(id)
    }
    // The output is fixed while open, so focus changes cannot move the overview.
    property string output: ""
    property int menuBarZone: 0
    property bool tileShown: false

    readonly property bool tracking: opened || tileShown
    onTrackingChanged: GlassTracker.inventoryUsers = Math.max(0, GlassTracker.inventoryUsers + (tracking ? 1 : -1))

    // Only retain small strip images in memory between nearby openings.
    // No compositor captures or polling while the overview is closed.
    property var thumbnails: []
    function thumbnail(key) {
        return thumbnails.find(entry => entry.key === key)?.source ?? ""
    }
    function remember(key, source) {
        if (!opened || SettingsPreferences.locked) return
        thumbnails = [{key, source}].concat(thumbnails.filter(entry => entry.key !== key).slice(0, 7))
        expireThumbnails.restart()
    }
    Timer { id: expireThumbnails; interval: 30000; onTriggered: root.thumbnails = [] }

    property var hints: ({})
    Connections {
        target: Hyprland
        function onRawEvent(event) {
            // A cached inventory can briefly predate the compositor event.
            if (/^(openwindow|closewindow|movewindow|moveworkspace|renameworkspace|minimized|pin)/.test(event.name))
                root.thumbnails = []
            const next = Model.track(root.hints, event.name, event.data, Hyprland.focusedMonitor?.name)
            if (next !== root.hints) root.hints = next
        }
    }
    function currentOn(name) {
        return hints[name] || Hyprland.monitors.values.find(monitor => monitor.name === name)?.activeWorkspace || null
    }
    readonly property var current: currentOn(Hyprland.focusedMonitor?.name)
    readonly property string label: Model.label(current)
    readonly property bool gaming: !!current && current.name === "gaming"

    readonly property var desktops: tracking
        ? Model.desktops(GlassTracker.workspaceInventory.clients, opened ? currentOn(output) : current, reserved) : []
    readonly property int windowCount: desktops.find(desktop => desktop.active)?.windows.length || 0

    property int requestedSnapshot: 0
    function open() {
        if (opened || SettingsPreferences.locked || !Hyprland.focusedMonitor) return
        leave.stop()
        pending = null
        output = Hyprland.focusedMonitor.name
        Hyprland.refreshToplevels()
        // The button may already be tracking; never start from its last poll.
        GlassTracker.clientsUpdated = 0
        requestedSnapshot = GlassTracker.captureSnapshot()
        opened = true
    }
    function targetOn(name) { return Model.desktops([], currentOn(name))[0]?.target }
    function close() {
        if (!opened) return
        // After the last window of a workspace is closed here, Hyprland focuses one
        // elsewhere as the overview leaves. Dismissing must not change workspace.
        const name = output, stay = targetOn(name)
        leaveThen(() => { if (stay !== undefined && targetOn(name) !== stay) focusWorkspace(stay) })
    }
    function toggle() { if (opened) close(); else open() }
    Connections {
        target: SettingsPreferences
        function onLockedChanged() {
            if (SettingsPreferences.locked) {
                root.thumbnails = []
                root.close()
            }
        }
    }

    function dispatch(lua, legacy) { Hyprland.dispatch(Hyprland.usingLua ? lua : legacy) }
    // Closing a layer returns keyboard focus to the previous window, which would
    // undo a switch made too early. Leave first, then change workspace or window.
    property var pending: null
    Timer {
        id: leave
        interval: root.transitionMs + 30
        onTriggered: {
            const action = root.pending
            root.pending = null
            if (action) action()
        }
    }
    function leaveThen(action) {
        pending = action
        opened = false
        leave.restart()
    }
    function focusWorkspace(target) {
        dispatch('hl.dsp.focus({workspace=' + JSON.stringify(target) + '})', 'workspace ' + target)
    }
    function showWorkspace(target) { leaveThen(() => focusWorkspace(target)) }
    function showWindow(address) {
        const window = Model.selector(address)
        if (!window) return
        leaveThen(() => {
            dispatch('hl.dsp.focus({window="' + window + '"})', 'focuswindow ' + window)
            dispatch('hl.dsp.window.bring_to_top()', 'bringactivetotop')
        })
    }
    function moveWindow(address, target) {
        const window = Model.selector(address)
        if (window) dispatch('hl.dsp.window.move({workspace=' + JSON.stringify(target) + ',window="' + window + '",follow=false})',
            'movetoworkspacesilent ' + target + ',' + window)
    }
    function removeDesktop(row) {
        // Hyprland disposes of an empty workspace when focus leaves it.
        const targets = desktops.filter(d => d.id > 0 && d.key !== row.key)
        const dest = targets.find(d => d.active) || targets[targets.length - 1]
        if (!dest || !(row.id > 0)) return
        WallpaperSettings.removeSpace(row.key)
        reserve(reserved.filter(id => id !== row.id))
        for (const client of row.windows) moveWindow(client.address, dest.target)
        if (row.active) showWorkspace(dest.target)
    }
    // Disconnect both preview streams before Hyprland destroys their source.
    // If an app asks to save a document, allow its preview to resume.
    property var pendingCloses: []
    property var closing: []
    function closeWindow(address) {
        if (!Model.selector(address) || closing.includes(address)) return
        closing = closing.concat([address])
        pendingCloses = pendingCloses.concat([address])
        if (!releaseFrames.running) releaseFrames.start()
    }
    Timer {
        id: releaseFrames
        interval: 80
        onTriggered: {
            for (const address of root.pendingCloses) {
                const window = Model.selector(address)
                if (!window || !root.desktops.some(d => d.windows.some(c => c.address === address))) continue
                root.dispatch('hl.dsp.window.close({window="' + window + '"})', 'closewindow ' + window)
            }
            root.pendingCloses = []
            resumeFrames.restart()
        }
    }
    Timer {
        id: resumeFrames
        interval: 750
        onTriggered: root.closing = root.pendingCloses
    }
}
