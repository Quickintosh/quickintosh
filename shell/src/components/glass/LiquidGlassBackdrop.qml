import QtQuick
import Quickshell
import qs.services

Item {
    id: root

    property string wallpaperPath: ""
    property string element: ""
    property color tint: Theme.glassTintFor(root.element)
    property size screenSize: Qt.size(1920, 1080)
    property point windowPosition: Qt.point(0, 0)

    property Item frozenSource: null
    property bool captureWindows: true
    property bool showDesktopItems: root.monitorName === "" || (Quickshell.screens.length > 0 && root.monitorName === Quickshell.screens[0].name)
    property bool showDesktopWidgets: true
    property real windowOpacity: 1.0
    property var windowOpacityByClass: ({})
    property string excludedAddress: ""
    property int excludedPid: 0
    property string monitorName: ""
    property rect captureRegion: glassRegion
    property rect glassRegion: Qt.rect(0, 0, 0, 0)
    property var quads: []
    property bool ready: true
    property bool retained:false
    property bool warm: false
    property bool instantReveal: false
    property int captureInterval: 400

    property real blurRadius: Theme.glassValue(root.element, "blurRadius")
    property real blurDownscale: RenderingState.blurScale
    property real aa: GlassTracker.backdropScale

    readonly property Item blurSource: RenderingState.blurEnabled ? blurFinal:fb
    // Glyph refraction needs the crisp scene, not the panel frosting pass.
    readonly property Item glyphSource: fb
    readonly property bool spotlight: element === "spotlight"
    readonly property bool currentInventory: !spotlight || !captureWindows ||
        GlassTracker.workspaceInventory.epoch === GlassTracker.workspaceEpoch
    readonly property bool sourcesReady: ready && warm && currentInventory && (!captureWindows || (windowsLoader.item !== null && windowsLoader.item.latched))
    // Keep the last completed blur only within this presentation and workspace.
    // A newly mapped client has geometry before it has a usable capture.
    property bool presented: false
    property int renderedPasses: 0
    readonly property bool publishLive: !spotlight || (sourcesReady && renderedPasses >= 3)
    readonly property bool captureSettled: spotlight
        ? ready && !GlassTracker.captureBlocked && presented : sourcesReady
    function discardFrame() {
        presented = false
        renderedPasses = 0
        holdLimit.stop()
    }
    onMonitorNameChanged: if (spotlight) discardFrame()
    onScreenSizeChanged: if (spotlight) discardFrame()
    onSourcesReadyChanged: {
        if (!spotlight) return
        renderedPasses = 0
        if (!ready || GlassTracker.captureBlocked || !RenderingState.blurEnabled) discardFrame()
        else if (!sourcesReady && presented && !holdLimit.running) holdLimit.start()
    }
    Timer {
        id: holdLimit
        interval: 1500
        onTriggered: if (!root.publishLive) root.presented = false
    }
    Connections {
        target: GlassTracker
        enabled: root.spotlight && root.ready
        function onTransitionEpochChanged() { root.discardFrame() }
        function onCaptureBlockedChanged() { root.discardFrame() }
        function onWorkspaceEpochChanged() {
            if (root.captureWindows) Qt.callLater(GlassTracker.captureSnapshot)
        }
    }
    // Prime the scene and horizontal pass, then release the vertical pass.
    // Keep rendering even when the held output has no damage of its own.
    FrameAnimation {
        running: root.spotlight && root.sourcesReady && !GlassTracker.captureBlocked && root.renderedPasses < 3
        onTriggered: {
            if (!running) return
            if (root.renderedPasses === 0) fb.scheduleUpdate()
            else if (root.renderedPasses === 1 && RenderingState.blurEnabled) blurIntermediate.scheduleUpdate()
            else if (root.renderedPasses === 2) {
                if (RenderingState.blurEnabled) blurFinal.scheduleUpdate()
                // The first consumer must be visible for Qt to render its source.
                root.presented = true
                holdLimit.stop()
            }
            root.renderedPasses++
        }
    }
    function refreshScene() {
        fb.scheduleUpdate()
        blurIntermediate.scheduleUpdate()
        if (publishLive) blurFinal.scheduleUpdate()
    }
    readonly property string shaderDir: Quickshell.shellDir + "/assets/shaders/liquidglass/"

    function registerQuad(q) {
        if (root.quads.indexOf(q) === -1)
            root.quads.push(q)
        regionTimer.restart()
    }

    function unregisterQuad(q) {
        var i = root.quads.indexOf(q)
        if (i !== -1)
            root.quads.splice(i, 1)
        regionTimer.restart()
    }

    function invalidateRegion() {
        regionTimer.restart()
    }

    function recomputeRegion() {
        var x0 = 1e9
        var y0 = 1e9
        var x1 = -1e9
        var y1 = -1e9
        var any = false
        for (var i = 0; i < root.quads.length; i++) {
            var q = root.quads[i]
            if (!q.visible || q.width <= 0 || q.height <= 0)
                continue
            any = true
            x0 = Math.min(x0, q.screenPosition.x)
            y0 = Math.min(y0, q.screenPosition.y)
            x1 = Math.max(x1, q.screenPosition.x + q.width)
            y1 = Math.max(y1, q.screenPosition.y + q.height)
        }
        var r = any ? Qt.rect(x0, y0, x1 - x0, y1 - y0) : Qt.rect(0, 0, 0, 0)
        if(!any && !root.ready)return
        if (r.x !== root.glassRegion.x || r.y !== root.glassRegion.y || r.width !== root.glassRegion.width || r.height !== root.glassRegion.height)
            root.glassRegion = r
    }

    onReadyChanged: {
        if (!ready && spotlight) warm=false
        if(ready)retained=true
        if(ready)Qt.callLater(function(){RenderingState.register(root.Window.window,root.element)})
        if (ready)
            warmTimer.restart()
    }

    // Clear the complete offscreen chain after a workspace settles. Partial
    // source damage must not retain a strip of an outgoing window.
    Connections {
        target: GlassTracker
        function onFastChanged() { if(!GlassTracker.fast && root.ready)settledUpdate.restart() }
        function onSnapshotSerialChanged() { if(!GlassTracker.fast && root.ready)settledUpdate.restart() }
    }
    Timer { id:settledUpdate;interval:0;onTriggered:{root.refreshScene()} }
    Timer {
        id: regionTimer
        interval: 0
        onTriggered: root.recomputeRegion()
    }

    Timer {
        id: warmTimer
        interval: 0
        running: root.ready
        onTriggered: {root.warm = true;root.refreshScene()}
    }

    width: 0
    height: 0

    Item {
        id: scene
        width: root.screenSize.width
        height: root.screenSize.height

        readonly property string outputName: root.monitorName || Quickshell.screens[0]?.name || ""
        readonly property bool useEngine: !WallpaperSettings.sharedVideos[outputName] && !GlassWallpaper.preview && !!WallpaperSettings.projectFor(outputName) && WallpaperSettings.options.videoEnabled
        readonly property string animatedPath:useEngine ? "engine:"+outputName : WallpaperSettings.videoFor(outputName) || (!WallpaperSettings.independent(outputName) && GlassWallpaper.videoActive ? ShellConfig.options.wallpaper.videoPath:"")
        Loader {
            id:animatedBackground
            anchors.fill:parent
            readonly property bool requested:ShellConfig.options.wallpaper.videoEnabled && !GlassWallpaper.preview &&
                scene.animatedPath!=='' && GlassWallpaper.videoFailures[scene.outputName]!==scene.animatedPath
            active:requested && (root.ready || root.retained) && !root.frozenSource
            sourceComponent:AnimatedBackdrop{path:scene.animatedPath;playing:GlassWallpaper.videoPlaying && ShellConfig.options.wallpaper.videoEnabled}
        }
        WallpaperCrossfade {
            visible:!animatedBackground.requested
            anchors.fill: parent
            path: WallpaperSettings.pathFor(root.monitorName) || root.wallpaperPath
            targetSize: Qt.size(scene.width, scene.height)
        }

        Rectangle{anchors.fill:parent;color:"black";opacity:ShellConfig.options.wallpaper.dim}
        DesktopSnapshot {
            anchors.fill: parent
            shown: root.ready && root.showDesktopItems
            widgetsShown: root.ready && root.showDesktopWidgets
        }

        Loader {
            id: windowsLoader
            anchors.fill: parent
            active: (root.ready || root.retained) && root.captureWindows
            sourceComponent: GlassWindows {
                capturing:root.ready
                quickRecovery:root.spotlight
                excludedAddress: root.excludedAddress
                excludedPid: root.excludedPid
                monitorName: root.monitorName
                region: root.captureRegion
                windowOpacity: root.windowOpacity
                opacityByClass: root.windowOpacityByClass
                captureInterval: root.captureInterval
            }
        }

        Rectangle {
            anchors.fill: parent
            color: root.tint
        }
    }

    ShaderEffectSource {
        id: fb
        visible: false
        live: root.ready
        sourceItem: root.frozenSource || scene
        hideSource: root.frozenSource === null
        textureSize: Qt.size(root.screenSize.width * root.aa, root.screenSize.height * root.aa)
    }

    ShaderEffect {
        id: blurH
        visible: false
        width: root.screenSize.width * root.aa * root.blurDownscale
        height: root.screenSize.height * root.aa * root.blurDownscale
        property variant u_in: fb
        property vector2d u_direction: Qt.vector2d(1.0, 0.0)
        property vector2d u_resolution: Qt.vector2d(fb.textureSize.width, fb.textureSize.height)
        property real u_radius: root.blurRadius
        vertexShader: Qt.resolvedUrl(root.shaderDir + "LiquidGlassBlur.vert.qsb")
        fragmentShader: Qt.resolvedUrl(root.shaderDir + "LiquidGlassBlur.frag.qsb")
    }

    ShaderEffectSource {
        id: blurIntermediate
        visible: false
        live: root.ready && RenderingState.blurEnabled
        sourceItem: blurH
        textureSize: Qt.size(blurH.width, blurH.height)
    }

    ShaderEffect {
        id: blurV
        visible: false
        width: blurH.width
        height: blurH.height
        property variant u_in: blurIntermediate
        property vector2d u_direction: Qt.vector2d(0.0, 1.0)
        property vector2d u_resolution: Qt.vector2d(fb.textureSize.width, fb.textureSize.height)
        property real u_radius: root.blurRadius
        vertexShader: Qt.resolvedUrl(root.shaderDir + "LiquidGlassBlur.vert.qsb")
        fragmentShader: Qt.resolvedUrl(root.shaderDir + "LiquidGlassBlur.frag.qsb")
    }

    ShaderEffectSource {
        id: blurFinal
        visible: false
        live: root.ready && RenderingState.blurEnabled && root.publishLive
        sourceItem: blurV
        textureSize: Qt.size(blurV.width, blurV.height)
    }
}
