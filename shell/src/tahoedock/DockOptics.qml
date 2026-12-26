pragma ComponentBehavior: Bound
import QtQuick
import Quickintosh.Render
import qs.services

// Measure once after decoding. The slot, pointer target and zoom stay independent.
Item {
    id: optics
    required property Image image
    property bool normalize: true
    readonly property string key: normalize && image.status === Image.Ready ? String(image.source) : ""
    property rect ink: Qt.rect(0, 0, 1, 1)
    readonly property real extent: Math.max(ink.width, ink.height)
    readonly property real target: Math.min(.91, .84 + ShellConfig.options.dockAppearance.iconOverflow / Math.max(1, width))
    readonly property real factor: normalize && extent > 0 ? Math.min(2.5, target / extent) : 1
    readonly property real dx: (.5 - ink.x - ink.width / 2) * width * factor
    readonly property real dy: (.5 - ink.y - ink.height / 2) * height * factor
    property string pending: ""
    function measure() {
        const url = key
        if (!url) { ink = Qt.rect(0, 0, 1, 1); return }
        const saved = DockIcons.inkCache.get(url)
        if (saved) { ink = saved; return }
        if (!image.visible || !image.Window.window?.visible || pending === url || !width || !height) return
        pending = url
        if (!image.grabToImage(result => {
            if (pending === url) pending = ""
            if (url !== key || !result.image) return
            const clearTile = LayeredIcons.appearance === "clear" && url.includes("/icon-materials-v2/")
            const box = DockInk.bounds(result.image, clearTile)
            const cache = DockIcons.inkCache
            if (cache.size >= 256) cache.delete(cache.keys().next().value)
            cache.set(url, box)
            ink = box
        }, Qt.size(128, 128))) pending = ""
    }
    onKeyChanged: Qt.callLater(measure)
    onVisibleChanged: if (visible) Qt.callLater(measure)
    Component.onCompleted: Qt.callLater(measure)
    Connections {
        target: optics.image.Window.window
        function onVisibleChanged() { Qt.callLater(optics.measure) }
    }
}
