import QtQuick
import Quickshell

// The installed applications, as one list that changes only when one is added or removed.
// Quickshell reports every step of an update, and each report would rebuild all of Spotlight's rows.
// A changed name or icon still arrives through the entry's own properties.
Scope {
    id: root

    property var entries: []

    function update() {
        const now = DesktopEntries.applications.values
        if (now.length !== entries.length || now.some((entry, i) => entry !== entries[i])) entries = Array.from(now)
    }

    Component.onCompleted: update()
    Connections {
        target: DesktopEntries.applications
        function onValuesChanged() { Qt.callLater(root.update) }
    }
}
