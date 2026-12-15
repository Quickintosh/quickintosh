pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
Singleton {
    IpcHandler {
        target: "macKeyboard"
        function dock(): void {
            ShellConfig.options.dockAppearance.enable = true
            ShellConfig.options.dockAppearance.hoverToReveal = !ShellConfig.options.dockAppearance.hoverToReveal
        }
        function settings(page: string): void {
            if (["sound", "displays", "keyboard", "shortcuts"].includes(page)) SettingsLauncher.open(page)
        }
        function desktop(action: string): void {
            if (!DesktopFiles.desktopFocused || DesktopFiles.renaming !== "" || WidgetState.typing || !DesktopFiles.selection.length) return
            if (action === "trash") DesktopFiles.trashMany(DesktopFiles.selection.slice())
            if (action === "preview") QuickLookState.show(DesktopFiles.selection.slice(), 0, "desktop")
        }
    }
}
