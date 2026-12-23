pragma Singleton
import QtQuick
import Quickshell
Singleton {
    property bool pending: Quickshell.env("QUICKINTOSH_RESTART_PID") === String(Quickshell.processId)
}
