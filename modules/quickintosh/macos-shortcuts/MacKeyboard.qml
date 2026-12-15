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
            if (["sound", "displays", "keyboard"].includes(page)) SettingsLauncher.open(page)
        }
    }
}
