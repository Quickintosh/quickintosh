import QtQuick
import QtCore
import QtQuick.Effects
import Quickshell
import qs.services

Item {
    id: root
    required property var app
    implicitWidth: 22
    implicitHeight: 22

    function normalized(value) {
        return String(value || "").toLowerCase().replace(/[^a-z0-9]/g, "")
    }
    readonly property var candidates: {
        if (app.app === AudioApps.shellId) return [AudioApps.shellIcon]
        const ids = [...new Set([app.app, app.binary, app.icon, app.name, app.node].filter(Boolean))]
        const paths = []
        const names = new Set()
        for (const id of ids) {
            const key = normalized(id)
            const entry = key && DesktopEntries.applications.values.find(e =>
                normalized(e.id) === key || normalized(e.name) === key)
            if (entry) {
                paths.push(IconResolver.forApp(entry))
                names.add(entry.icon)
            }
            paths.push(IconResolver.forAppId(id), IconResolver.resolve(id))
        }
        // A minimal desktop session may have no active icon theme.
        names.add(app.icon)
        for (const name of names) {
            if (!name || !/^[a-zA-Z0-9_.-]+$/.test(name)) continue
            for (const size of [256, 128, 64, 48, 512, 96, 32, 24, 16]) {
                const file = StandardPaths.locate(StandardPaths.GenericDataLocation,
                    "icons/hicolor/" + size + "x" + size + "/apps/" + name + ".png")
                if (String(file)) { paths.push(String(file)); break }
            }
        }
        return [...new Set(paths.filter(path => path && !String(path).includes("image-missing")))]
    }
    property int attempt: 0
    onCandidatesChanged: attempt = 0
    Image {
        id: logo
        anchors.fill: parent
        sourceSize: Qt.size(72, 72)
        fillMode: Image.PreserveAspectFit
        source: root.candidates[root.attempt] || ""
        onStatusChanged: if (status === Image.Error) Qt.callLater(root.tryNext)
    }
    function tryNext() {
        if (logo.status === Image.Error && attempt < candidates.length) ++attempt
    }
    // Google Material Icons 3.0.1, device/2x_web/ic_graphic_eq_white_48dp.png (Apache-2.0)
    Image {
        anchors.centerIn: parent
        width: 16
        height: 16
        visible: logo.status !== Image.Ready
        source: "wave.png"
        mipmap: true
        layer.enabled: true
        layer.effect: MultiEffect { colorization: 1; colorizationColor: Theme.accent }
    }
}
