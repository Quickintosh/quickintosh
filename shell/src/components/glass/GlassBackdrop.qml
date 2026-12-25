import QtQuick
import Quickshell
import qs.services

LiquidGlassBackdrop {
    id: root

    property var hostWindow:null
    readonly property var win:hostWindow || QsWindow.window
    readonly property var scr: win ? win.screen : null

    readonly property var floatingClient: win && !win.anchors ? GlassTracker.clientsSnapshot.find(c => c.pid === Quickshell.processId && c.title === win.title && c.mapped !== false && !c.hidden) || null : null
    readonly property var floatingFrame: floatingClient && RenderingState.geometryAvailable ? RenderingState.geometry[String(floatingClient.address || '').replace(/^0x/i, '').toLowerCase()] || null : null
    function computePosition() {
        if (!win)
            return Qt.point(0, 0)
        if (!win.anchors) {
            const at = floatingFrame?.at || floatingClient?.at
            if (at) return Qt.point(at[0] - (scr?.x || 0), at[1] - (scr?.y || 0))
            return Qt.point((screenSize.width-win.width)/2, (screenSize.height-win.height)/2)
        }
        var a = win.anchors
        var m = win.margins
        var sw = screenSize.width
        var sh = screenSize.height
        var x = a.left ? m.left : (a.right ? sw - win.width - m.right : (sw - win.width) / 2)
        var y = a.top ? m.top : (a.bottom ? sh - win.height - m.bottom : (sh - win.height) / 2)
        return Qt.point(x, y)
    }

    readonly property string nativeTarget:({menus:'menus',cc:'cc',notifcenter:'notifications',notifpopup:'banners',spotlight:'spotlight',widgets:'widgets','widget-editor':'editor',osd:'osd',ai:'assistant',power:'power'})[root.element] || (root.element==='' ? 'menubar':'')
    readonly property bool nativeOverride:root.nativeTarget!=='' && NativeGlassState.applied(root.nativeTarget)
    onNativeOverrideChanged:if(nativeOverride)Qt.callLater(function(){root.revealed=true})
    property bool needed:true
    property bool preload:false
    property bool preloadReady:!PrivacyPresentation.fullscreen(root.scr?.name || "")
    onPreloadReadyChanged:if(preloadReady && preload)GlassPrewarm.enqueue(root)
    property bool materialPrepared:false
    property bool prewarming:false
    // The window stays mapped while closed, reduced to a single pixel by its owner.
    property bool resting:false
    property bool presentationActive:root.win!==null && root.win.visible
    property bool warmupHeld:false
    function syncPresentation(){
        const active=root.preload && root.presentationActive
        if(active!==warmupHeld){warmupHeld=active;GlassPrewarm.activePanels=Math.max(0,GlassPrewarm.activePanels+(active ? 1:-1))}
        if(active && prewarming)GlassPrewarm.remove(root)
    }
    onPresentationActiveChanged:{
        if (spotlight && !presentationActive) discardFrame()
        syncPresentation()
    }
    // Keep the prepared QML/scene graph, not a mapped full-screen transparent surface.
    Binding{target:root.win;property:"visible";value:root.prewarming || root.presentationActive || root.resting;when:root.preload && root.win!==null}
    property Item warmItem:null
    // Child visibility follows its parent; restoring an inherited false value
    // after warm-up would pin the panel content invisible.
    Binding{target:root.warmItem;property:"opacity";value:1;when:root.prewarming && root.warmItem!==null}
    function prepareMaterial(done){
        if(!warmItem || warmItem.width<=0 || warmItem.height<=0){done();return}
        if(!warmItem.grabToImage(result=>done()))done()
    }
    property rect preparationRegion:Qt.rect(0,0,screenSize.width,screenSize.height)
    captureRegion:!root.prewarming && root.presentationActive && glassRegion.width>0 && glassRegion.height>0 ? glassRegion:root.preparationRegion
    property bool gateEnabled:!root.nativeOverride &&  !Theme.plainSurfaces
    property int gateTimeout: 1200
    property bool revealed: !gateEnabled
    readonly property bool glassReady: ready && captureSettled

    ready: root.needed && !root.nativeOverride && !Theme.plainSurfaces && root.win !== null && (root.preload ? (root.prewarming || root.presentationActive):root.win.visible)
    captureInterval: ShellConfig.options.glass.captureIntervalMs
    instantReveal:true

    property int revealFrames: 0
    onGlassReadyChanged: {
        revealFrames = 0
        if ((root.element==="spotlight" && !root.presentationActive) || (!ready && !root.captureSettled)) revealed = !gateEnabled
    }
    FrameAnimation {
        running: root.gateEnabled && root.glassReady && !root.revealed
        onTriggered: {
            if (++root.revealFrames >= 2) root.revealed = true
        }
    }

    onWinChanged: {
        if (win)
            GlassRegistry.register(win, root)
    }
    Component.onCompleted: {
        if (win)
            GlassRegistry.register(win, root)
        root.syncPresentation();if(root.preload)GlassPrewarm.enqueue(root)
    }

    Timer {
        interval: root.gateTimeout
        running: root.ready && root.gateEnabled && !root.revealed
        onTriggered: root.revealed=true
    }

    Binding {
        target: root.win ? root.win.contentItem : null
        property: "opacity"
        value: (root.prewarming || (root.preload && !root.presentationActive)) ? 0 : (root.revealed ? 1 : 0)
        when: (root.gateEnabled || root.preload) && root.win !== null && root.win !== undefined
    }
    Component.onDestruction:{GlassPrewarm.remove(root);if(root.warmupHeld)GlassPrewarm.activePanels=Math.max(0,GlassPrewarm.activePanels-1);GlassRegistry.unregister(root)}

    wallpaperPath: GlassWallpaper.path
    screenSize: scr ? Qt.size(scr.width, scr.height) : Qt.size(1, 1)
    monitorName: scr ? scr.name : ""
    windowPosition: computePosition()
    captureWindows: ShellConfig.options.glass.captureWindows
    windowOpacity: ShellConfig.options.glass.windowOpacity
    windowOpacityByClass: ShellConfig.options.glass.windowOpacityByClass
}
