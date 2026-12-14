"""Attach startup readiness to instantiated desktop components and publish real milestones."""
from pathlib import Path
import sys,shutil
root=Path(sys.argv[1]);here=Path(__file__).parent
p=root/'shell.qml';s=p.read_text()
old='function status(): string { return "ready" }'
assert old in s
s=s.replace(old,'function status(): string { return appRoot.bootReady ? "ready" : "loading" }\n        function bootProgress(): int { return appRoot.bootStage }')
s=s.replace('LazyLoader { active: appRoot.interfaceShown && ShellConfig.options.dockAppearance.enable; Dock {} }', 'LazyLoader { id: bootDock; activeAsync: appRoot.interfaceShown && ShellConfig.options.dockAppearance.enable; Dock {} }')
s=s.replace('LazyLoader { active: appRoot.interfaceShown && (!GameMode.enabled || KeepAwake.enabled); DesktopLayer {} }','LazyLoader { id: bootDesktop; activeAsync: appRoot.interfaceShown && (!GameMode.enabled || KeepAwake.enabled); DesktopLayer {} }')
assert 'id: bootDock' in s and 'id: bootDesktop' in s
s=s.replace('    id: appRoot' ,'''    id: appRoot
    property bool bootReady:false
    property bool startupCovered:true
    Timer {
        interval:160;repeat:true;triggeredOnStart:true
        running:appRoot.bootReady && appRoot.startupCovered
        onTriggered:if(!bootLayers.running)bootLayers.running=true
    }
    Process {
        id:bootLayers
        command:["hyprctl","-j","layers"]
        stdout:StdioCollector {onStreamFinished:if(!text.includes("quickintosh:startup"))appRoot.startupCovered=false}
        onExited:code=>{if(code!==0)appRoot.startupCovered=false}
    }
    readonly property bool dockReady: !ShellConfig.options.dockAppearance.enable ||
        (bootDock.active && !bootDock.loading && bootDock.item !== null)
    readonly property bool desktopReady: (GameMode.enabled && !KeepAwake.enabled) ||
        (bootDesktop.active && !bootDesktop.loading && bootDesktop.item !== null)
    readonly property int bootStage: {
        if (bootReady) return 5
        if (!ShellConfig.ready) return 0
        if (!startupDecided) return 1
        if (lockScreen.locked) return 4
        if (!interfaceShown) return 2
        return 2 + Number(dockReady) + Number(desktopReady)
    }
    // Recheck after component construction and pending startup bindings settle.
    function commitBoot() {
        if (!bootReady && bootStage === 4) {
            bootReady = true
            if (Quickshell.env("QUICKINTOSH_BOOT_QS")) bootNotify.running = true
        }
    }
    onBootStageChanged: if (bootStage === 4) Qt.callLater(commitBoot)
    Process {
        id: bootNotify
        command: ["timeout", "2", Quickshell.env("QUICKINTOSH_BOOT_QS") || "qs",
                  "-p", Quickshell.shellDir + "/BootScreen.qml", "ipc", "call", "startup", "finish"]
    }
''',1)
anchor='enabled: appRoot.interfaceShown && appRoot.riceBarVisible && ShellConfig.options.topbar.notchVisible'
assert anchor in s
s=s.replace(anchor,'enabled: !appRoot.startupCovered && appRoot.interfaceShown && appRoot.riceBarVisible && ShellConfig.options.topbar.notchVisible')
p.chmod(p.stat().st_mode|0o200);p.write_text(s)
shutil.copy(Path(sys.argv[2]) if len(sys.argv)>2 else here/'BootScreen.qml',root/'BootScreen.qml')
