import QtQuick
import Quickshell
import Quickshell.Io
import "LogoCatalog.js" as Catalog

// Reads the saved choice directly. The settings service also writes that file,
// so a second copy of it must not run beside the starting shell.
LogoMark {
    id: root
    waitForPicture: true
    options: {
        try { return JSON.parse(saved.text()).topbar || null }
        catch (error) { return null }
    }
    tint: Catalog.startupColor(options)
    FileView {
        id: saved
        path: Quickshell.env("HOME") + "/.config/quickintosh/shell-config.json"
        blockLoading: true
        printErrors: false
    }
}
