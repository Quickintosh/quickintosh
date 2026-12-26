import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import qs.services
import qs.components.glass

Item {
    id: root
    property var window: null
    property bool allowZoom: true
    readonly property bool foreground: nativeClient ? nativeClient.focusHistoryID === 0 : Window.active
    property bool showMaximize: true
    property real buttonSize: 12
    property real spacing: 8
    property string nativeAddress: ''
    property bool _minimized: false
    property bool _minimizeRequested: false
    property var _maxTarget: null
    property var _resizeRequest: null
    property bool _focusRequested: false
    property bool _inventoryHeld: false
    property var _normalGeometry: null
    property var _minimizeSnapshot: null
    property var _restoreRequest: null
    property bool _initialFitDone: false
    property bool _forgetAgain: false
    readonly property bool hyprlandSession: Quickshell.env('HYPRLAND_INSTANCE_SIGNATURE') !== ''
    readonly property string ipcTarget: 'wc_' + Quickshell.processId + '_' + Date.now() + '_' + Math.random().toString(36).slice(2)
    readonly property var nativeClient: {
        const own = GlassTracker.clientsSnapshot.filter(c => c.pid === Quickshell.processId && c.mapped !== false)
        const cached = own.find(c => c.address === root.nativeAddress)
        if (cached) return cached
        const candidates = own.filter(c => c.title === root.window?.title)
        return candidates.length === 1 ? candidates[0] : null
    }
    readonly property bool maximized: _maxTarget !== null ? _maxTarget : nativeClient ? Number(nativeClient.fullscreen) === 1 : !hyprlandSession && !!window && window.maximized
    readonly property bool compositorMinimized: String(nativeClient?.workspace?.name || '').startsWith('special:hidden_qimin_')
    readonly property bool minimized: _minimized || _minimizeRequested || compositorMinimized
    readonly property bool hovered: closeButton.hovered || minimizeButton.hovered || maximizeButton.hovered
    signal closeRequested()
    implicitWidth: buttonSize * (showMaximize ? 3 : 2) + spacing * (showMaximize ? 2 : 1)
    implicitHeight: 24

    function refresh() { GlassTracker.clientsUpdated = 0; GlassTracker.captureSnapshot() }
    function holdInventory() {
        const wanted = !!window && window.visible && !_minimized
        if (wanted === _inventoryHeld) return
        _inventoryHeld = wanted
        GlassTracker.inventoryUsers = Math.max(0, GlassTracker.inventoryUsers + (wanted ? 1 : -1))
    }
    Component.onCompleted: { holdInventory(); refresh() }
    Component.onDestruction: if (_inventoryHeld) GlassTracker.inventoryUsers = Math.max(0, GlassTracker.inventoryUsers - 1)
    Connections { target: root.window; ignoreUnknownSignals: true
        function onVisibleChanged() {
            if (!root.window.visible) {
                pendingMinimize.stop()
                if (!root._minimized) root._minimizeRequested = false
            }
            root.holdInventory(); if (root.window.visible) root.refresh()
        }
        function onBackingWindowVisibleChanged() { if (root.window.backingWindowVisible) root.refresh() }
    }
    Connections { target: GlassTracker
        function onSnapshotSerialChanged() { root.fitInitialWindow(); root.applyPending() }
        function onMonitorSnapshotsChanged() { root.fitInitialWindow(); root.applyPending() }
    }
    onNativeClientChanged: {
        if (nativeClient) {
            const address = nativeClient.address
            if (nativeAddress !== address) Qt.callLater(function() { root.nativeAddress = address })
            if (_maxTarget !== null && (Number(nativeClient.fullscreen) === 1) === _maxTarget) _maxTarget = null
            if (!minimized && !maximized && !_restoreRequest && Number(nativeClient.fullscreen) === 0)
                _normalGeometry = JSON.parse(JSON.stringify(nativeClient))
        }
        fitInitialWindow(); applyPending()
        if (pendingMinimize.running && nativeClient) {
            pendingMinimize.stop()
            minimize()
        }
    }
    // The first click can arrive before the compositor inventory. Never pick
    // another window by focus if two windows have the same title.
    Timer {
        id: pendingMinimize
        interval: 200
        onTriggered: if (root.window?.visible && !root.minimized) root.window.minimized = true
    }
    function requestWindow(action) {
        Quickshell.execDetached([Quickshell.env('QUICKINTOSH_CLI') || 'quickintosh',
                                  'ipc', 'call', 'windowManager', action, nativeClient.address])
    }
    function minimize() {
        if (!window?.visible || minimized || remember.running) return
        if (hyprlandSession && Quickshell.env('QUICKINTOSH_CLI')) {
            if (nativeClient) requestWindow('minimize')
            else { pendingMinimize.start(); refresh() }
            return
        }
        _minimizeSnapshot = nativeClient ? JSON.parse(JSON.stringify(nativeClient)) : null
        _resizeRequest = null
        _minimizeRequested = true
        remember.running = true
    }
    function restore() {
        pendingMinimize.stop()
        if (compositorMinimized) {
            requestWindow('restore')
            return true
        }
        const needsForget = minimized
        if (_minimized && _minimizeSnapshot)
            _restoreRequest = {client: _minimizeSnapshot, normal: _normalGeometry, serial: GlassTracker.snapshotSerial}
        _minimizeRequested = false
        _minimized = false
        if (window) window.minimized = false
        if (needsForget) removeRecord()
        holdInventory(); refresh()
        return false
    }
    function removeRecord() {
        if (forget.running) _forgetAgain = true
        else forget.running = true
    }
    function focusWindow() { _focusRequested = true; refresh(); applyPending() }
    function resize(width, height) {
        if (!window || maximized || minimized || width <= 0 || height <= 0) return
        _resizeRequest = {width: width, height: height}
        refresh(); applyPending()
    }
    function workarea() {
        const mon = GlassTracker.monitorSnapshots.find(m => m.id === nativeClient?.monitor)
        if (!mon) return null
        const r = mon.reserved || [0, 0, 0, 0], scale = mon.scale || 1
        return {x: mon.x + r[0], y: mon.y + r[1], width: Math.floor(mon.width / scale) - r[0] - r[2], height: Math.floor(mon.height / scale) - r[1] - r[3], scale: scale}
    }
    function fitInitialWindow() {
        if (_initialFitDone || !nativeClient || !window?.backingWindowVisible || _restoreRequest) return
        const area = workarea()
        if (!area) return
        _initialFitDone = true
        if (maximized || !nativeClient.floating || _resizeRequest) return
        const c = nativeClient
        if (c.size[0] > area.width || c.size[1] > area.height || c.at[0] < area.x || c.at[1] < area.y || c.at[0] + c.size[0] > area.x + area.width || c.at[1] + c.size[1] > area.y + area.height) {
            const ratio = Math.max(.1, window.devicePixelRatio || 1) / area.scale
            _resizeRequest = {width: c.size[0] / ratio, height: c.size[1] / ratio}
        }
    }
    function applyPending() {
        if (!window || !nativeClient || dispatcher.running || minimized) return
        const selector = JSON.stringify('address:' + nativeClient.address)
        if (_restoreRequest) {
            if (!window.backingWindowVisible || GlassTracker.snapshotSerial <= _restoreRequest.serial) return
            const request = _restoreRequest, wasMaximized = Number(request.client.fullscreen) === 1
            const geometry = wasMaximized ? request.normal : request.client
            let script = ''
            if (geometry?.floating && geometry.size && geometry.at) {
                script += 'hl.dispatch(hl.dsp.window.float({action="enable",window=' + selector + '}));'
                script += 'hl.dispatch(hl.dsp.window.resize({x=' + Math.round(geometry.size[0]) + ',y=' + Math.round(geometry.size[1]) + ',window=' + selector + '}));'
                script += 'hl.dispatch(hl.dsp.window.move({x=' + Math.round(geometry.at[0]) + ',y=' + Math.round(geometry.at[1]) + ',window=' + selector + '}));'
            }
            if (wasMaximized) script += 'hl.dispatch(hl.dsp.window.fullscreen({mode="maximized",action="set",window=' + selector + '}));'
            _restoreRequest = null
            if (script) {
                _maxTarget = wasMaximized
                dispatcher.script = script; dispatcher.running = true
                return
            }
        }
        if (_resizeRequest && !maximized) {
            const area = workarea()
            if (!area) return
            const ratio = Math.max(.1, window.devicePixelRatio || 1) / area.scale
            const size = _resizeRequest; _resizeRequest = null
            // Whole Qt logical pixels prevent configure rounding from growing
            // a clamped window past the workarea at fractional/high scaling.
            const width = Math.round(Math.floor(Math.min(size.width, area.width / ratio)) * ratio)
            const height = Math.round(Math.floor(Math.min(size.height, area.height / ratio)) * ratio)
            const x = Math.max(area.x, Math.min(nativeClient.at[0], area.x + area.width - width)), y = Math.max(area.y, Math.min(nativeClient.at[1], area.y + area.height - height))
            dispatcher.script = 'hl.dispatch(hl.dsp.window.resize({x=' + width + ',y=' + height + ',window=' + selector + '}));hl.dispatch(hl.dsp.window.move({x=' + x + ',y=' + y + ',window=' + selector + '}))'
            dispatcher.running = true
        } else if (_focusRequested) {
            _focusRequested = false
            dispatcher.script = 'hl.dispatch(hl.dsp.focus({window=' + selector + '}))'
            dispatcher.running = true
        }
    }
    function toggleMaximize() {
        if (!allowZoom) return
        if(WindowManager.mode==='macos' && nativeClient){
            dispatcher.script='if hl._quickintoshWM then hl._quickintoshWM.zoom('+JSON.stringify(nativeClient.address)+',false) end'
            dispatcher.running=true;return
        }

        if (!window || dispatcher.running || minimized) return
        if (nativeClient) {
            if (!maximized) _normalGeometry = JSON.parse(JSON.stringify(nativeClient))
            _maxTarget = !maximized
            _resizeRequest = null
            dispatcher.script = 'hl.dispatch(hl.dsp.window.fullscreen({mode="maximized",action="toggle",window=' + JSON.stringify('address:' + nativeClient.address) + '}))'
            dispatcher.running = true
        } else {
            // Non-Hyprland compositors honor the native xdg state directly.
            window.fullscreen = false
            window.maximized = !window.maximized
        }
    }
    Binding { target: root.window; property: 'visible'; value: false; when: root._minimized && !!root.window; restoreMode: Binding.RestoreBindingOrValue }
    Process {
        id: dispatcher
        property string script: ''
        command: ['hyprctl', 'eval', script]
        onExited: code => { if (code !== 0) { root._maxTarget = null; console.warn('Window action failed:', code) } root.refresh(); Qt.callLater(root.applyPending) }
    }
    Process {
        id: remember
        command: ['@@capturePython@@/bin/python3', Quickshell.shellDir + '/window-controls/window_state.py', 'remember', JSON.stringify({token:root.ipcTarget,target:root.ipcTarget,pid:Quickshell.processId,title:root.window?.title || '',client:root.nativeClient,normalClient:root._normalGeometry})]
        onExited: code => {
            if (code === 0 && root._minimizeRequested) root._minimized = true
            else if (code === 0) root.removeRecord()
            root._minimizeRequested = false
            root.holdInventory()
            if (code !== 0) console.warn('Could not minimize window:', code)
        }
    }
    Process { id: forget; command: ['@@capturePython@@/bin/python3', Quickshell.shellDir + '/window-controls/window_state.py', 'forget', root.ipcTarget]
        onExited: if (root._forgetAgain) { root._forgetAgain = false; Qt.callLater(function() { forget.running = true }) }
    }
    IpcHandler { target: root.ipcTarget
        function restore(): void { root.restore() }
        function close(): void { root.restore(); root.closeRequested() }
    }
    component TrafficButton: AbstractButton {
        id: trafficButton
        required property string kind
        implicitWidth: root.buttonSize; implicitHeight: root.buttonSize
        hoverEnabled: true; focusPolicy: Qt.TabFocus
        background: Rectangle { anchors.fill: parent; anchors.margins: -3; radius: width / 2; color: 'transparent'; border.width: 1; border.color: Theme.accent; visible: parent.visualFocus; antialiasing: true }
        contentItem: Image {
            source: Quickshell.shellDir + '/assets/window-controls/titlebutton-' +
                    (!trafficButton.enabled || (!root.foreground && ShellConfig.options.terminalChrome.dimInactive && !(root.hovered && ShellConfig.options.terminalChrome.hoverSymbols)) ? 'close-backdrop' :
                     kind + (!ShellConfig.options.terminalChrome.hoverSymbols ? '' : trafficButton.down ? '-active' : root.hovered ? '-hover' : '')) + '-dark@2.png'
            fillMode: Image.PreserveAspectFit; smooth: true; mipmap: true
        }
        Accessible.name: I18n.tr(kind === 'close' ? 'Close Window' : kind === 'minimize' ? 'Minimize' : root.maximized ? 'Restore Window' : 'Maximize Window')
    }
    Row {
        anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter; spacing: root.spacing
        TrafficButton { id: closeButton; objectName: 'window-close'; kind: 'close'; onClicked: root.closeRequested() }
        TrafficButton { id: minimizeButton; objectName: 'window-minimize'; kind: 'minimize'; enabled: !!root.window; onClicked: root.minimize() }
        TrafficButton { id: maximizeButton; objectName: 'window-maximize'; kind: root.maximized ? 'restore' : 'maximize'; visible: root.showMaximize; enabled: root.allowZoom && !!root.window; onClicked: root.toggleMaximize() }
    }
}
