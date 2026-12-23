import qs.services as RenderPolicy
import Quickshell
import QtQuick
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.services

Item {
    id: root
    property string excludedAddress: ""
    property int excludedPid: 0
    function excludes(ipc) {return ipc && ((root.excludedPid>0 && (ipc.pid===root.excludedPid || String(ipc.title || "").startsWith("Quickintosh Quick Look"))) || (root.excludedAddress!=="" && root.addressOf(ipc.address)===root.addressOf(root.excludedAddress)))}

    readonly property real coordinateScale: 1 / Number(Quickshell.env("QT_SCALE_FACTOR") || 1)
    function normalizedIpc(client) {
        if (!client || coordinateScale === 1) return client
        const next = Object.assign({}, client)
        if (client.at) next.at = [root.monitorX+(client.at[0]-root.monitorX)*coordinateScale,
                                  root.monitorY+(client.at[1]-root.monitorY)*coordinateScale]
        if (client.size) next.size = [client.size[0]*coordinateScale,client.size[1]*coordinateScale]
        return next
    }
    readonly property var stackOrder: {
        const order={}
        GlassTracker.clientsSnapshot.forEach((client,index)=>{order[root.addressOf(client.address)]=index})
        return order
    }
    property string monitorName: ""
    property rect region: Qt.rect(0, 0, 0, 0)
    property real attachMargin: GlassTracker.captureMargin
    property real windowOpacity: 1.0
    property bool capturing:true
    property bool quickRecovery: false
    readonly property bool workspaceTextureHold:root.capturing && GlassTracker.workspaceTextureTransition && root.preciseGeometry
    readonly property bool preciseGeometry:root.capturing && RenderingState.geometryAvailable
    readonly property var motionGeometry:root.capturing ? RenderingState.geometry:({})
    property double lastCaptureFrame:0
    FrameAnimation{
        running:root.capturing && RenderingState.glassFps>0
        onTriggered:{
            const now=Date.now();if(now-root.lastCaptureFrame<1000/RenderingState.glassFps-.5)return
            root.lastCaptureFrame=now
            for(let i=0;i<windowsRepeater.count;i++){const view=windowsRepeater.itemAt(i);if(view && view.shown && !view.sourceClosed)view.captureFrame()}
        }
    }
    property bool inventoryHeld:false
    function syncInventory(){if(inventoryHeld===capturing)return;inventoryHeld=capturing;GlassTracker.captureUsers=Math.max(0,GlassTracker.captureUsers+(inventoryHeld ? 1:-1));if(inventoryHeld)root.requiredSnapshot=GlassTracker.captureRequestSerial || GlassTracker.captureSnapshot()}
    onCapturingChanged:{
        syncInventory()
        if (!capturing) {latched=false; everLatched=false}
        else if (monitorObject && requiredSnapshot!==2147483647) restartGate(0)
    }
    property int captureInterval: 400
    property var opacityByClass: ({})

    function opacityFor(windowClass) {
        var wanted = String(windowClass || "").toLowerCase()
        if (wanted !== "" && root.opacityByClass) {
            for (var key in root.opacityByClass) {
                if (String(key).toLowerCase() === wanted)
                    return Number(root.opacityByClass[key])
            }
        }
        return root.windowOpacity
    }

    readonly property var monitorObject: {
        var ms = GlassTracker.monitorSnapshots
        for (var i = 0; i < ms.length; i++) {
            if (ms[i].name === root.monitorName)
                return ms[i]
        }
        return null
    }
    readonly property real monitorX: monitorObject ? (monitorObject.x ?? 0) : 0
    readonly property real monitorY: monitorObject ? (monitorObject.y ?? 0) : 0

    function workspaceVisible(ipc, workspace) {
        if(!ipc || !root.monitorObject)return false
        if(ipc.pinned===true)return true
        const id=workspace?.id ?? ipc.workspace?.id
        // QObject workspace state changes before the last IPC geometry snapshot.
        // Read both live monitor state and the snapshot used for positioning.
        for(const monitor of GlassTracker.monitorSnapshots){
            if(monitor.id!==ipc.monitor && monitor.id!==root.monitorObject.id)continue
            const live=Hyprland.monitors.values.find(item=>item.name===monitor.name)
            const regular=live?.activeWorkspace?.id ?? monitor.activeWorkspace?.id
            const special=monitor.specialWorkspace
            const target=ipc.workspace
            const specialName=special?.address || special?.name
            if((id!==undefined && id===regular)
                || (special?.id && id===special.id)
                || (specialName && specialName===(target?.address || target?.name)))return true
        }
        return false
    }

    function windowLayer(ipc) {
        if (!ipc) return 0
        if (ipc.pinned) return 4000
        var special = ipc.workspace && String(ipc.workspace.name).indexOf("special:") === 0
        return (special ? 2000 : 0) + (ipc.floating ? 1000 : 0)
    }

    readonly property rect visibleRegion: Qt.rect(
        Math.max(0, region.x), Math.max(0, region.y),
        Math.max(0, Math.min(monitorObject ? monitorObject.width / (monitorObject.scale || 1) * root.coordinateScale : 0, region.x + region.width) - Math.max(0, region.x)),
        Math.max(0, Math.min(monitorObject ? monitorObject.height / (monitorObject.scale || 1) * root.coordinateScale : 0, region.y + region.height) - Math.max(0, region.y)))

    onMonitorObjectChanged: root.recount()
    onVisibleRegionChanged: root.recount()

    property int requiredSnapshot:2147483647
    function addressOf(value) {return String(value || "").replace(/^0x/i,"").toLowerCase()}
    function expectedPending() {
        var clients=GlassTracker.clientsSnapshot
        for(var entry of clients) {
            var c=root.normalizedIpc(entry)
            if(root.excludes(c) || c.hidden || c.mapped === false || !root.workspaceVisible(c,null) || root.opacityFor(c["class"])<=0 || !c.at || !c.size) continue
            const x=c.at[0]-root.monitorX,y=c.at[1]-root.monitorY,r=root.visibleRegion
            if(x>=r.x+r.width || x+c.size[0]<=r.x || y>=r.y+r.height || y+c.size[1]<=r.y) continue
            var ready=false
            for(var i=0;i<windowsRepeater.count;i++) {
                var view=windowsRepeater.itemAt(i)
                if(view && view.ipc && addressOf(view.ipc.address)===addressOf(c.address) && view.hasContent) {ready=true;break}
            }
            if(!ready)return true
        }
        return false
    }
    Connections {
        target:GlassTracker
        function onWorkspaceTextureTransitionChanged(){
            if(!GlassTracker.workspaceTextureTransition && root.capturing){
                for(let i=0;i<windowsRepeater.count;i++){
                    const item=windowsRepeater.itemAt(i)
                    if(item && item.shown && !item.sourceClosed)item.captureFrame()
                }
            }
        }
    }
    property int pending: 0
    property bool graceDone: false
    property bool timedOut: false
    property bool latched: false
    property bool everLatched: false

    function recount() {
        var n = 0
        for (var i = 0; i < windowsRepeater.count; i++) {
            var it = windowsRepeater.itemAt(i)
            if (it && it.pending)
                n++
        }
        root.pending = n
        root.check()
    }

    function check() {
        // A latch from a previous inventory is not proof that a new front
        // window has a texture. Never present wallpaper as its replacement.
        if(!root.capturing || GlassTracker.captureBlocked || root.expectedPending() || root.pending>0){root.latched=false;return}
        if (!root.latched && root.monitorObject !== null && root.visibleRegion.width>0 && root.visibleRegion.height>0 && GlassTracker.snapshotSerial>=root.requiredSnapshot && root.graceDone && ((!root.expectedPending() && root.pending === 0) || root.timedOut)) {
            root.latched = true
            root.everLatched = true
        }
    }

    function restartGate(grace) {
        root.latched = false
        root.graceDone = false
        root.timedOut = false
        graceTimer.interval = grace
        graceTimer.restart()
        timeoutTimer.restart()
        root.recount()
    }

    Timer {
        id: graceTimer
        interval: 0
        running: true
        onTriggered: {
            root.graceDone = true
            root.check()
        }
    }

    Timer {
        id: timeoutTimer
        interval: 2000
        running: true
        onTriggered: {
            root.timedOut = true
            root.check()
        }
    }

    Connections {
        target: GlassTracker

        function onSnapshotSerialChanged(){root.recount()}
        function onTransitionEpochChanged() {
            root.requiredSnapshot=GlassTracker.captureSnapshot()
            root.restartGate(180)
        }

        function onCaptureBlockedChanged() {
            if (GlassTracker.captureBlocked) {
                root.everLatched = false
                root.latched = false
            } else {
                root.restartGate(180)
            }
        }
    }

    Component.onCompleted:syncInventory()
    Component.onDestruction:if(inventoryHeld)GlassTracker.captureUsers--

    Repeater {
        id: windowsRepeater
        model: Hyprland.toplevels
        onItemAdded: root.recount()
        onItemRemoved: root.recount()

        Item {
            id:viewport
            required property var modelData
            readonly property var rendered:root.motionGeometry[root.addressOf(modelData.address)] || null
            readonly property var clipBox:rendered && rendered.clipActive!==false ? (rendered.clip || null):null
            x:clipBox ? (clipBox[0]-root.monitorX)*root.coordinateScale:0
            y:clipBox ? (clipBox[1]-root.monitorY)*root.coordinateScale:0
            width:clipBox ? clipBox[2]*root.coordinateScale:root.monitorObject ? root.monitorObject.width/(root.monitorObject.scale || 1)*root.coordinateScale:0
            height:clipBox ? clipBox[3]*root.coordinateScale:root.monitorObject ? root.monitorObject.height/(root.monitorObject.scale || 1)*root.coordinateScale:0
            clip:true
            z:view.z
            opacity:Math.max(0,Math.min(1,rendered?.opacity ?? 1))
            readonly property alias ipc:view.ipc
            readonly property alias hasContent:view.hasContent
            readonly property alias pending:view.pending
            readonly property alias shown:view.shown
            readonly property alias sourceClosed:view.sourceClosed
            onOpacityChanged:root.recount()
            function captureFrame(){if(root.capturing && !root.workspaceTextureHold && view.windowSource && !view.sourceClosed && !view.dying)view.captureFrame()}
        ScreencopyView {
            id: view

            property var modelData:viewport.modelData

            readonly property var ipc: root.normalizedIpc(viewport.rendered ? Object.assign({},modelData.lastIpcObject,{at:viewport.rendered.at,size:viewport.rendered.size}):modelData.lastIpcObject)
            readonly property bool onScreen: ipc !== undefined && ipc !== null
                && modelData.wayland !== null
                && root.monitorObject !== null
                && (root.preciseGeometry && viewport.rendered!==null ? viewport.rendered.visible:root.workspaceVisible(ipc, modelData.workspace))
                // Retained render telemetry may outlive its workspace animation.
                // Once settled, the live workspace is authoritative.
                && (GlassTracker.fast || root.workspaceVisible(ipc, modelData.workspace))
                && !root.excludes(ipc)
                && ipc.hidden !== true
                && ipc.mapped !== false
                && ipc.at !== undefined && ipc.size !== undefined
            readonly property bool shown: onScreen && !GlassTracker.captureBlocked
                && root.visibleRegion.width > 0 && root.visibleRegion.height > 0
                && (ipc.at[0] - root.monitorX) < (root.visibleRegion.x + root.visibleRegion.width + root.attachMargin)
                && (ipc.at[0] - root.monitorX + ipc.size[0]) > (root.visibleRegion.x - root.attachMargin)
                && (ipc.at[1] - root.monitorY) < (root.visibleRegion.y + root.visibleRegion.height + root.attachMargin)
                && (ipc.at[1] - root.monitorY + ipc.size[1]) > (root.visibleRegion.y - root.attachMargin)
            readonly property bool inRegion: shown
                && (ipc.at[0] - root.monitorX) < (root.visibleRegion.x + root.visibleRegion.width)
                && (ipc.at[0] - root.monitorX + ipc.size[0]) > root.visibleRegion.x
                && (ipc.at[1] - root.monitorY) < (root.visibleRegion.y + root.visibleRegion.height)
                && (ipc.at[1] - root.monitorY + ipc.size[1]) > root.visibleRegion.y
            readonly property bool dying: GlassTracker.closing && GlassTracker.closingAddress !== ""
                && modelData.address !== undefined && String(modelData.address).replace(/^0x/i, "").toLowerCase() === GlassTracker.closingAddress
            readonly property real rank: {
                const index=root.stackOrder[root.addressOf(ipc?.address)]
                return index===undefined ? (ipc?.focusHistoryID ?? 0):-index
            }

            readonly property real captureOpacity: root.opacityFor(ipc ? ipc["class"] : "")
            readonly property bool translucent: captureOpacity > 0 && captureOpacity < 1
            readonly property bool pending: inRegion && captureOpacity > 0 && !hasContent && gate.calm
            onPendingChanged: root.recount()
            onOpacityChanged: root.recount()

            property bool sourceClosed:false
            property bool sourceRetained:false
            property int restartFailures:0
            readonly property var windowSource:modelData.wayland
            onWindowSourceChanged:{sourceRetained=false;if(windowSource){sourceClosed=false;restartFailures=0}}
            Connections{
                target:view.windowSource
                ignoreUnknownSignals:true
                function onClosed(){view.sourceClosed=true;restartTimer.stop();view.restarting=false}
            }
            onHasContentChanged:if(hasContent){restartFailures=0;Qt.callLater(function(){if(view.hasContent && !view.sourceClosed)view.sourceRetained=true})}
            property bool restarting: false

            function restart() {
                if(sourceClosed || !shown || restarting)return
                restartFailures++
                restarting = true
                restartTimer.restart()
            }

            Timer {
                id: restartTimer
                interval:Math.min(4000,80*Math.pow(2,Math.min(6,Math.max(0,view.restartFailures-1))))
                onTriggered: view.restarting = false
            }

            CaptureGate {
                id: gate
                restartDelay: root.quickRecovery && view.inRegion && view.restartFailures < 3 ? 175 : 8000
                wanted: root.capturing && view.shown && view.captureOpacity > 0
                streaming: true
                calm: !GlassTracker.captureBlocked
                hasContent: view.hasContent
                interval: root.captureInterval
                onRequestFrame: if(root.capturing && !root.workspaceTextureHold && view.windowSource && !view.sourceClosed && !view.dying)view.captureFrame()
                onRestartRequested: view.restart()
            }

            captureSource: root.capturing && (gate.armed || view.sourceRetained) && view.onScreen && !GlassTracker.captureBlocked && view.captureOpacity>0 && !restarting && !dying && !sourceClosed ? modelData.wayland : null
            // Quickshell requests the next frame when the current one is rendered.
            // Do not throttle video to the snapshot timer or suspend it during movement.
            live: RenderingState.glassFps===0 && root.capturing && !(root.workspaceTextureHold && view.hasContent) && gate.wanted && !restarting && !dying && !sourceClosed
            onStopped: { if (gate.wanted && !dying && !sourceClosed && !root.workspaceTextureHold) view.restart() }
            visible: shown || opacity > 0.001
            opacity: shown && hasContent && !dying ? (translucent ? 1 : Math.min(1, captureOpacity)) : 0
            Behavior on opacity {
                NumberAnimation {
                    duration:RenderPolicy.ShellMotion.duration(0)
                    easing.type: Easing.BezierSpline
                    easing.bezierCurve: ShellMotion.effectsCurve
                }
            }
            layer.enabled: translucent
            layer.effect: ShaderEffect {
                property real bgAlpha: view.captureOpacity
                property real lumaLow: 0.12
                property real lumaHigh: 0.45

                vertexShader: Qt.resolvedUrl(Quickshell.shellDir + "/assets/shaders/liquidglass/WindowAlpha.vert.qsb")
                fragmentShader: Qt.resolvedUrl(Quickshell.shellDir + "/assets/shaders/liquidglass/WindowAlpha.frag.qsb")
            }
            x: ipc && ipc.at ? ipc.at[0] - root.monitorX - viewport.x:0
            y: ipc && ipc.at ? ipc.at[1] - root.monitorY - viewport.y:0
            width: ipc && ipc.size ? ipc.size[0] : 0
            height: ipc && ipc.size ? ipc.size[1] : 0
            z: root.windowLayer(ipc) - rank
        }
        }
    }
}
