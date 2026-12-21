pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Window
import Quickshell
import qs.services

ControllerPanel {
    id: page
    readonly property bool focused: visible && !!Window.window?.active
    activeClient: focused
    signal sidebarRequested()
    onCloseRequested: {
        if(Controllers.desktop) sidebarRequested()
        else page.navigate("games")
    }
    onLibraryRequested: SettingsState.open(["quickintosh","ipc","call","rice","gaming"])
}
