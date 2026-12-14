"""Attach startup readiness to instantiated desktop components and event-loop health."""
from pathlib import Path
import sys,shutil
root=Path(sys.argv[1]);here=Path(__file__).parent
p=root/'shell.qml';s=p.read_text()
old='function status(): string { return "ready" }'
assert old in s
s=s.replace(old,'function status(): string { return appRoot.bootReady ? "ready" : "loading" }')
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
    property double bootTick:0
    property int bootStable:0
    Timer {
        interval:100;repeat:true;running:!appRoot.bootReady
        onTriggered:{
            const now=Date.now(),gap=appRoot.bootTick ? now-appRoot.bootTick:0
            appRoot.bootTick=now
            const visibleReady=lockScreen.locked || (appRoot.interfaceShown && (!ShellConfig.options.dockAppearance.enable || (bootDock.active && !bootDock.loading && bootDock.item !== null)) && ((GameMode.enabled && !KeepAwake.enabled) || (bootDesktop.active && !bootDesktop.loading && bootDesktop.item !== null)))
            if(ShellConfig.ready && appRoot.startupDecided && visibleReady && gap>0 && gap<180)appRoot.bootStable++
            else appRoot.bootStable=0
            if(appRoot.bootStable>=5)appRoot.bootReady=true
        }
    }
''',1)
anchor='enabled: appRoot.interfaceShown && appRoot.riceBarVisible && ShellConfig.options.topbar.notchVisible'
assert anchor in s
s=s.replace(anchor,'enabled: !appRoot.startupCovered && appRoot.interfaceShown && appRoot.riceBarVisible && ShellConfig.options.topbar.notchVisible')
p.chmod(p.stat().st_mode|0o200);p.write_text(s)
shutil.copy(Path(sys.argv[2]) if len(sys.argv)>2 else here/'BootScreen.qml',root/'BootScreen.qml')
