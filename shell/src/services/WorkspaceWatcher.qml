pragma Singleton
import QtQml
import Quickshell
import Quickshell.Hyprland

Singleton {
    signal changed()

    // Special workspaces need separate handling even if the focused workspace stays put.
    function dispatch(event) {
        if (/^(workspace|activespecial)(v2)?$/.test(event.name)) changed()
    }

    Component.onCompleted: Hyprland.rawEvent.connect(dispatch)
    Component.onDestruction: Hyprland.rawEvent.disconnect(dispatch)
}
