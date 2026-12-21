pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.services

Scope {
    id: root
    required property var shell
    function go(name) {
        if(name==="library") { Controllers.openQuickGaming();return }
        if(Controllers.locked || Controllers.protectedGame || !Controllers.enabled) return
        Controllers.quickMenu=""
        if(name==="controllers" || name==="overlay") {
            Controllers.open(name)
            return
        }
        Controllers.page=""
        MenuCoordinator.close()
        if(name==="desktop") {
            Controllers.leaveDesktop()
            shell.ccOpened=false
            shell.notifCenterOpened=false
            shell.appleMenuOpened=false
            shell.spotlightOpened=false
            NotchState.close()
            WidgetState.closeGallery()
        } else if(name==="controlCenter") shell.ccOpened=true
        else if(name==="notifications") shell.notifCenterOpened=true
        else if(name==="launchpad") LauncherState.openApplications()
        else if(name==="spotlight") {LauncherState.pendingAction="spotlight";LauncherState.requested()}
        else if(name==="system") shell.appleMenuOpened=true
        else if(name==="island") Controllers.revealIsland()
        else if(name==="switcher" || name==="windows") Controllers.showSwitcher(name==="windows")
        else if(name==="settings") SettingsLauncher.open("controllers")
        else if(name==="gallery") WidgetState.openGallery("desktop")
        else if(["dock","menus","widgets"].includes(name)) Controllers.desktopArea=name
    }
    function perform(code) {
        if(Controllers.locked || Controllers.protectedGame || !Controllers.enabled) return
        if(code===109 || code===111) {
            Controllers.quickMenu=code===109?"radial":"list"
            return
        }
        const action=({5:"overlay",104:"library",105:"controlCenter",106:"spotlight",107:"notifications",
            108:"switcher",112:"controllers",113:"desktop"})[code]
        if(action) go(action)
    }
    Connections {
        target:Controllers
        function onControllerSettingsRequested(destination) {
            root.shell.ccOpened=false
            MenuCoordinator.close()
            SettingsLauncher.open(destination)
        }
        function onSystemAction(code) { root.perform(code) }
        function onDestination(name) {root.go(name)}
    }
    GlobalShortcut {
        appid:"quickintosh"
        name:"gaming"
        description:"QuickGaming"
        onPressed:Controllers.openQuickGaming()
    }
    GlobalShortcut {
        appid:"quickintosh"
        name:"gaming-overlay"
        description:I18n.tr("Gaming Overlay")
        onPressed:Controllers.open("overlay")
    }
    LazyLoader {
        active:!!Controllers.quickMenu && !Controllers.locked && !Controllers.protectedGame
        PanelWindow {
            id: overlay
            color:"transparent"
            screen:Quickshell.screens.find(s=>s.name===Hyprland.focusedMonitor?.name) || Quickshell.screens[0]
            anchors {top:true;bottom:true;left:true;right:true}
            exclusiveZone:-1
            WlrLayershell.namespace:"quickintosh:controller-menu"
            WlrLayershell.layer:WlrLayer.Overlay
            WlrLayershell.keyboardFocus:WlrKeyboardFocus.Exclusive
            ControllerMenu {
                anchors.fill:parent
                focus:true
                onChosen: name=>root.go(name)
            }
        }
    }
}
