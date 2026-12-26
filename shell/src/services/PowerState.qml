pragma Singleton
import Quickshell

// The dialog owns confirmation. This service only records a pending request.
Singleton {
    property int selection: -1
    readonly property var choices: ["poweroff", "reboot", "bios", "logout"]
    readonly property string action: choices[selection] ?? ""

    function request(name) {
        const index = choices.indexOf(name)
        if (index >= 0) selection = index
    }
    function clear() { selection = -1 }
}
