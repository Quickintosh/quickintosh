import QtQuick
import Quickshell
import qs.services

// Quickintosh panel and search material. The backdrop owns the shared texture.
Item {
    id: surface
    property Item backdrop
    property bool trackingPaused: false
    property bool autoDarken: true
    property real cornerRadius: 20
    property Item searchShape
    readonly property string section: backdrop?.element ?? ""
    // The captured texture already includes the selected tint.
    readonly property bool searchMaterial: section === "spotlight" || !!searchShape
    readonly property real density: searchMaterial ? Math.min(1, Theme.glassValue("spotlight", "tintAlpha") / .9) : 0
    // A clear search pane keeps a little of the live background. Explicit
    // opacity/edge settings and other desktop surfaces keep their own values.
    function searchDefault(key, value, clearValue) {
        if (!searchShape || Theme.glassOverridden(section, key) || Theme.glassOverridden("*", key))
            return value
        return clearValue + (value - clearValue) * density
    }
    property real refractionWidth: Theme.glassValue(section, "refractionWidth")
    property real highlightStrength: Theme.glassValue(section, "highlightStrength")
    property real materialOpacity: Theme.glassValue(section, "materialOpacity")
    property real centerOpacity: searchDefault("centerOpacity", Theme.glassValue(section, "centerOpacity"), .82)
    readonly property bool settled: !!backdrop?.ready && !!backdrop.captureSettled
    readonly property bool mapped: visible && !!Window.window?.visible && width > 0 && height > 0
    readonly property bool tracking: mapped && !!backdrop && !trackingPaused
    readonly property point screenPosition: Qt.point(frame.x, frame.y)
    property rect frame: Qt.rect(0, 0, 0, 0)
    property Item owner

    function attach() {
        const next = mapped ? backdrop : null
        if (owner === next) return
        owner?.unregisterQuad(surface)
        owner = next
        owner?.registerQuad(surface)
        measure()
    }

    function measure() {
        // Detaching a layer can notify geometry before tracking rebinds.
        const scene = backdrop
        if (!tracking || !scene || scene !== owner) return
        const a = mapToItem(null, 0, 0)
        const b = mapToItem(null, width, height)
        const origin = scene.windowPosition
        const rect = Qt.rect(origin.x + a.x, origin.y + a.y, b.x - a.x, b.y - a.y)
        if (rect.x !== frame.x || rect.y !== frame.y || rect.width !== frame.width || rect.height !== frame.height) {
            frame = rect
            scene.invalidateRegion()
        }
    }

    onMappedChanged: attach()
    onBackdropChanged: attach()
    onTrackingChanged: measure()
    onWidthChanged: measure()
    onHeightChanged: measure()
    Component.onCompleted: attach()
    Component.onDestruction: owner?.unregisterQuad(surface)
    Connections {
        target: surface.Window.window
        enabled: surface.tracking && !!surface.backdrop?.ready
        function onAfterAnimating() { surface.measure() }
    }
    Connections {
        target: surface.backdrop
        enabled: surface.tracking
        ignoreUnknownSignals: true
        function onWindowPositionChanged() { surface.measure() }
        function onScreenSizeChanged() { surface.measure() }
    }

    ShaderEffect {
        anchors.fill: parent
        visible: !!scene && surface.mapped && surface.settled && surface.frame.width > 0 && surface.frame.height > 0
        opacity: surface.materialOpacity
        property variant scene: surface.backdrop?.blurSource ?? null
        property vector4d bounds: Qt.vector4d(width, height, surface.frame.width / Math.max(width, 1),
                                              surface.frame.height / Math.max(height, 1))
        property vector4d viewport: Qt.vector4d(surface.frame.x, surface.frame.y,
            Math.max(1, surface.backdrop?.screenSize.width ?? 1), Math.max(1, surface.backdrop?.screenSize.height ?? 1))
        property vector4d plate: surface.searchShape
            ? Qt.vector4d(surface.searchShape.pad, surface.searchShape.pad, surface.searchShape.bar.width, surface.searchShape.bar.height)
            : Qt.vector4d(0, 0, width, height)
        property vector4d optics: Qt.vector4d(surface.cornerRadius,
            surface.refractionWidth,
            Theme.glassValue(surface.section, "magnifyGlassStrength"),
            Theme.glassValue(surface.section, "rgbDriftStrength"))
        property vector4d finish: Qt.vector4d(surface.searchDefault("highlightWidth", Theme.glassValue(surface.section, "highlightWidth"), 1.5),
            surface.highlightStrength * (1 - surface.density) * (1 - surface.density),
            Theme.glassValue(surface.section, "saturation"), surface.centerOpacity)
        property vector2d shade: surface.autoDarken && !surface.searchMaterial && ShellConfig.options.appearance.glassAutoDarken
            ? Qt.vector2d(ShellConfig.options.appearance.glassDarkenThreshold, ShellConfig.options.appearance.glassDarkenStrength)
            : Qt.vector2d(1, 0)
        property vector4d shortcut0: surface.searchShape?.budVector(0) ?? Qt.vector4d(0,0,0,0)
        property vector4d shortcut1: surface.searchShape?.budVector(1) ?? Qt.vector4d(0,0,0,0)
        property vector4d shortcut2: surface.searchShape?.budVector(2) ?? Qt.vector4d(0,0,0,0)
        property vector4d shortcut3: surface.searchShape?.budVector(3) ?? Qt.vector4d(0,0,0,0)
        fragmentShader: Qt.resolvedUrl(Quickshell.shellDir + "/assets/shaders/prism/"
            + (surface.searchShape ? "SearchPrism" : "Prism") + ".frag.qsb")
    }
}
