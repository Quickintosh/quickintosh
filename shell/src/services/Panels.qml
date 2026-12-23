pragma Singleton
import QtQuick
import Quickshell

// Which panel of the menu bar is open. Opening one closes the menu that was open before it.
Singleton {
    id: root
    property bool ccOpened: false
    property bool notifCenterOpened: false
    property bool appleMenuOpened: false
    property bool spotlightOpened: false
    property bool aiOpened: false
    property bool aboutOpened: false
    property bool wifiOpened: false
    property bool ethernetOpened: false
    property bool bluetoothOpened: false
    property bool batteryOpened: false
    property bool volumeOpened: false
    // Where the status item that opened each one is.
    property int wifiX: 0
    property int ethernetX: 0
    property int bluetoothX: 0
    property int batteryX: 0
    property int volumeX: 0

    readonly property bool anyOpened: ccOpened || notifCenterOpened || appleMenuOpened || spotlightOpened || aiOpened ||
        aboutOpened || wifiOpened || ethernetOpened || bluetoothOpened || batteryOpened || volumeOpened ||
        StatusMenuState.brightnessOpened || NotchState.expanded

    function toggleAt(name, x) {
        root[name + "X"] = x
        root[name + "Opened"] = !root[name + "Opened"]
    }

    // About is a window: what dismisses the menus leaves it open.
    function closeMenus() {
        for (const name of ["cc", "notifCenter", "appleMenu", "spotlight", "ai", "wifi", "ethernet", "bluetooth", "battery", "volume"])
            root[name + "Opened"] = false
        NotchState.close()
    }

    // The status panels are windows that report to StatusMenuState themselves.
    property var owners: ({})
    function report(name) {
        const owner = owners[name] || (owners[name] = { closeRequested: () => { root[name] = false } })
        if (root[name]) StatusMenuState.activate(owner)
        else StatusMenuState.release(owner)
    }
    onCcOpenedChanged: { if (ccOpened) notifCenterOpened = false; report("ccOpened") }
    onNotifCenterOpenedChanged: { if (notifCenterOpened) ccOpened = false; report("notifCenterOpened") }
    onAppleMenuOpenedChanged: report("appleMenuOpened")
    onSpotlightOpenedChanged: report("spotlightOpened")
    onAiOpenedChanged: report("aiOpened")
}
