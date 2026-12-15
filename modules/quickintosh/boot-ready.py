"""Attach startup readiness to instantiated desktop components and publish real milestones."""
from pathlib import Path
import re,sys,shutil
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

# Keep the shell's layer surfaces unmapped until the restart splash has left.
# Use the window's original binding again after handoff. Lock surfaces use the
# session-lock protocol and must never be delayed by a desktop splash.
startup = root / 'startup'
startup.mkdir(exist_ok=True)
(startup / 'qmldir').write_text('singleton Gate Gate.qml\n')
(startup / 'Gate.qml').write_text('''pragma Singleton
import QtQuick
import Quickshell
Singleton {
    property bool pending: Quickshell.env("QUICKINTOSH_RESTART_PID") === String(Quickshell.processId)
}
''')
# These asynchronous loaders can map windows before a child Binding completes.
# Resume their normal warm-up once the splash has actually disappeared.
deferred = {
    'ui/topbar/statusarea/notifcenter/NotifCenter.qml': 'root.warmed || presence.present',
    'ui/topbar/menubar/applemenu/AppleMenuWindow.qml': 'root.warmed || presence.present',
    'ui/topbar/statusarea/controlcenter/ControlCenter.qml': 'root._ccLoaderActive || root._ccWarmed',
    'ui/topbar/statusarea/spotlight/SpotlightWindow.qml': 'root._spotlightLoaded',
}
windows = re.compile(r'\b(?:PanelWindow|FloatingWindow|PopupWindow)\s*\{')
for path in root.rglob('*.qml'):
    rel = path.relative_to(root)
    if rel.parts[0] in {'tools', 'startup'} or (len(rel.parts) == 1 and path != p):
        continue
    text = path.read_text()
    if not windows.search(text):
        continue
    text = windows.sub(lambda m: m[0] + '\n    Binding on visible { when: Startup.Gate.pending; value: false }\n', text)
    activation = deferred.get(rel.as_posix())
    if activation:
        assert text.count('active: ' + activation) == 1, rel
        text = text.replace('active: ' + activation, 'active: !Startup.Gate.pending && (' + activation + ')')
    if rel.as_posix() == 'ui/desktop/DesktopLayer.qml':
        # The desktop itself has no explicit visibility binding. Set it before
        # incubation completes instead of hiding an already mapped surface.
        text = text.replace('Binding on visible { when: Startup.Gate.pending; value: false }',
                            'visible: !Startup.Gate.pending', 1)
    text, count = re.subn(r'^import ', 'import qs.startup as Startup\nimport ', text, count=1, flags=re.M)
    assert count, rel
    if path == p:
        text = text.replace('    property bool startupCovered:true',
                            '    property bool startupCovered:true\n    onStartupCoveredChanged: if (!startupCovered) Startup.Gate.pending = false')
    path.chmod(path.stat().st_mode | 0o200)
    path.write_text(text)
