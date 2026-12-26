pragma Singleton
import Quickshell
import Quickshell.Io

Singleton {
    // Only the child process receives the optional initial page.
    function open(page = "") {
        Quickshell.execDetached({
            command: ["quickshell", "-p", Quickshell.shellPath("installer.qml")],
            environment: page ? { QUICKINTOSH_INSTALLER_PAGE: page } : {}
        })
    }
}
