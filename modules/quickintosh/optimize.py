"""Local performance fixes; keep the original shell's features and glass rendering."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(name,old,new,count=1):
 p=root/name;s=p.read_text()
 if old not in s:raise ValueError(f'Missing optimization anchor in {name}: {old[:70]}')
 p.write_text(s.replace(old,new,count))

spot='ui/topbar/statusarea/spotlight/SpotlightWindow.qml'
# Keep the popup's compiled scene, unmap its window while closed, and warm it asynchronously.
edit(spot,'    property bool _spotlightLoaded: false','''    property bool _spotlightLoaded: false
    Timer { interval: 1800; running: true; onTriggered: root._spotlightLoaded = true }
    property double lastMetadataRefresh: 0
    Timer {
        id: metadataRefresh
        interval: 180
        onTriggered: {
            if (!root.opened || Date.now() - root.lastMetadataRefresh < 10000) return
            root.lastMetadataRefresh = Date.now()
            RecentFiles.refresh()
            root.refreshClipHistory()
            root.refreshUserActions()
            if (root.wallpaperList.length === 0) root.refreshWallpaperList()
        }
    }''')
edit(spot,'''            RecentFiles.refresh()
            root.refreshClipHistory()
            root.refreshUserActions()
            root.refreshWallpaperList()''','''            metadataRefresh.restart()''')
edit(spot,'        active: root._spotlightLoaded','        active: root._spotlightLoaded\n        asynchronous: !root.opened')
edit(spot,'                id: win','                id: win\n                visible: root.opened || hideAnim.running')
edit(spot,'                    root._spotlightLoaded = false','                    // Retain the compiled popup; visible=false unmaps the window.')
# First creation can happen in the background. Do not focus or animate a hidden window.
edit(spot,'''                    showAnim.start()
                    searchField.forceActiveFocus()''','''                    if (root.opened) {
                        showAnim.start()
                        searchField.forceActiveFocus()
                    }''')
edit(spot,'                    showAnim.start()\n                }\n\n                function refreshClipboard','                    showAnim.start()\n                    searchField.forceActiveFocus()\n                }\n\n                function refreshClipboard')
edit(spot,'duration: ShellMotion.enter();','duration: Math.min(160, ShellMotion.enter());')
edit(spot,'duration: ShellMotion.exit(1.5);','duration: Math.min(120, ShellMotion.exit(1.5));')
edit(spot,'duration: ShellMotion.split(1.5);','duration: Math.min(180, ShellMotion.split(1.5));')
edit(spot,'                GlassBackdrop { element: "spotlight" }','                GlassBackdrop { element: "spotlight"; gateTimeout: 120 }')
# Exclude directories before descending, rather than walking every excluded subtree.
a=(root/spot).read_text();start=a.index('    readonly property string findExcludes: {');end=a.index('    readonly property string fileIndexCache:',start)
a=a[:start]+'''    readonly property string findExcludes: {
        var parts = ["-name '.*'"]
        var excludes = ShellConfig.options.spotlight.indexing.excludePaths
        for (var i = 0; i < excludes.length; i++) {
            var safe = String(excludes[i]).replace(/'/g, "")
            if (safe.length > 0) parts.push("-name '" + safe + "'")
        }
        return "\\\\( " + parts.join(" -o ") + " \\\\) -prune -o"
    }
'''+a[end:];(root/spot).write_text(a)
# Cache app sorting/category lookup across launches, search edits and popup creation.
edit(spot,'    function wrapApp(entry, cat) {','''    readonly property var alphabeticalApps: DesktopEntries.applications.values.slice().sort(function(a, b) { return a.name.localeCompare(b.name) })
    readonly property var cachedAppItems: {
        var sorted = root.sortAppsByUsage(root.alphabeticalApps)
        var out = []
        for (var i = 0; i < sorted.length; i++) out.push(root.wrapApp(sorted[i], root.categoryForApp(sorted[i])))
        return out
    }

    function wrapApp(entry, cat) {''')
a=(root/spot).read_text();start=a.index('                property var appItems: {');end=a.index('                property var fileItems:',start)
a=a[:start]+'                readonly property var appItems: root.cachedAppItems\n'+a[end:];(root/spot).write_text(a)
edit(spot,'DesktopEntries.applications.values.slice().sort(function(a, b) { return a.name.localeCompare(b.name) })\n                            return allApps','root.alphabeticalApps\n                            return allApps')
# Virtualize rows: preserve categories, suggestions, files, thumbnails and click actions.
grid='ui/topbar/statusarea/spotlight/SpotlightCategoryGrid.qml';s=(root/grid).read_text()
start=s.index('                                delegate: Item {');brace=s.index('{',start);depth=1;end=brace+1
while depth:
 if s[end]=='{':depth+=1
 elif s[end]=='}':depth-=1
 end+=1
tile=s[brace+1:end-1]
tile=tile.replace('active: tile.modelData.isVideo === true','active: root.visible && tile.modelData.isVideo === true')
start=s.index('        Flickable {\n            id: scrollArea')
s=s[:start]+'''        ListView {
            id: scrollArea
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            reuseItems: true
            // Prepare two viewports asynchronously instead of constructing
            // whole rows of icons on the first wheel event that exposes them.
            cacheBuffer: Math.max(200, height * 2)
            pixelAligned: true
            boundsBehavior: Flickable.StopAtBounds
            model: root.rowModel
            delegate: Item {
                required property var modelData
                width: scrollArea.width
                height: modelData.title !== "" ? 28 : 100
                Text {
                    visible: parent.modelData.title !== ""
                    text: parent.modelData.title
                    color: Theme.ink(parent, false)
                    opacity: 0.55
                    font.family: root.fontFamilyMedium
                    font.pixelSize: 13
                    font.weight: Font.DemiBold
                    renderType: Text.NativeRendering
                }
                Row {
                    spacing: 10
                    Repeater {
                        model: parent.parent.modelData.items
                        delegate: Tile {}
                    }
                }
            }
        }
    }
}
'''
pos=s.index('    ColumnLayout {')
s=s[:pos]+'''    readonly property int columns: Math.max(1, Math.floor((root.width + 10) / 88))
    readonly property var rowModel: {
        var groups = root.sectioned
            ? [{title: I18n.tr("Suggestions"), items: root.filteredItems.slice(0, root.suggestionsCount)},
               {title: I18n.tr("Récents"), items: root.filteredItems.slice(root.suggestionsCount)}]
            : [{title: "", items: root.filteredItems}]
        var rows = []
        for (var g = 0; g < groups.length; g++) {
            if (groups[g].items.length === 0) continue
            if (groups[g].title !== "") rows.push({title: groups[g].title, items: []})
            for (var i = 0; i < groups[g].items.length; i += root.columns)
                rows.push({title: "", items: groups[g].items.slice(i, i + root.columns)})
        }
        return rows
    }

    component Tile: Item {'''+tile+'\n    }\n\n'+s[pos:];(root/grid).write_text(s)
# Resolve each themed icon once, shared across the dock, grids, widgets and search.
edit('services/IconResolver.qml','    function byName(name) {\n        return name ? root.retheme(Quickshell.iconPath(name, true)) : ""\n    }','''    property var iconCache: ({})
    Connections { target: Theme; function onIconThemeChanged() { root.iconCache = ({}) } }
    Connections { target: DesktopEntries.applications; function onValuesChanged() { root.iconCache = ({}) } }
    function byName(name) {
        if (!name) return ""
        var key = Theme.iconTheme + ":" + name
        if (root.iconCache[key] !== undefined) return root.iconCache[key]
        var value = root.retheme(Quickshell.iconPath(name, true))
        root.iconCache[key] = value
        return value
    }''')
# Pause background capture for retained but hidden panels.
edit('components/glass/GlassBackdrop.qml','    ready: !Theme.plainSurfaces','    ready: !Theme.plainSurfaces && (!root.win || root.win.visible)')
edit('components/glass/GlassBackdrop.qml','    captureWindows: ShellConfig.options.glass.captureWindows','    captureWindows: root.ready && ShellConfig.options.glass.captureWindows')
edit('components/glass/LiquidGlassBackdrop.qml','active: root.captureWindows','active: root.ready && root.captureWindows')
edit('components/glass/LiquidGlassBackdrop.qml','shown: root.showDesktopItems','shown: root.ready && root.showDesktopItems')
edit('components/glass/LiquidGlassBackdrop.qml','widgetsShown: root.showDesktopWidgets','widgetsShown: root.ready && root.showDesktopWidgets')
# Monitor/workspace snapshots are event-driven; keep window geometry capture responsive.
tracker='components/glass/GlassTracker.qml'
edit(tracker,'        if (!monitorQuery.running) monitorQuery.running = true\n        Hyprland.refreshMonitors()\n        Hyprland.refreshToplevels()','        Hyprland.refreshToplevels()')
edit(tracker,'    property int captureUsers: 0','''    function refreshMonitorSnapshot() {
        if (!monitorQuery.running) monitorQuery.running = true
        Hyprland.refreshMonitors()
    }
    property int captureUsers: 0
    onCaptureUsersChanged: {
        if (captureUsers > 0) { refreshMonitorSnapshot(); refreshWindows() }
    }''')
edit(tracker,'            var n = event.name','''            var n = event.name
            if (root.transitionEvents.indexOf(n) !== -1 || n === "focusedmon" || n.indexOf("monitor") === 0)
                root.refreshMonitorSnapshot()''')
edit(tracker,'    property int captureIdleInterval: 200','    property int captureIdleInterval: 500')
# CPU/memory process scans only while an energy view is visible.
edit('services/ShellConfig.qml','    property var previousSample: ({})','''    property var energyObservers: ({})
    readonly property bool energyVisible: Object.keys(root.energyObservers).length > 0
    function watchEnergy(id, active) {
        var next = Object.assign({}, root.energyObservers)
        if (active) next[id] = true
        else delete next[id]
        root.energyObservers = next
    }
    property var previousSample: ({})''')
for name,identity in [('ui/settings/pages/BatteryPage.qml','battery-settings'),('ui/topbar/statusarea/battery/BatteryPanel.qml','battery-panel')]:
 p=root/name;s=p.read_text()
 if 'import Quickshell\n' not in s:s=s.replace('import QtQuick\n','import QtQuick\nimport Quickshell\n',1)
 s=s.replace('    id: root','''    id: root
    readonly property bool energyActive: visible && (QsWindow.window ? QsWindow.window.visible : false)
    onEnergyActiveChanged: ShellConfig.watchEnergy("'''+identity+'''", energyActive)
    Component.onDestruction: ShellConfig.watchEnergy("'''+identity+'''", false)''',1)
 p.write_text(s)

# Native compositor shortcuts avoid spawning the shell router and IPC client per keypress.
edit('services/LauncherState.qml', 'import Quickshell\n', 'import Quickshell\nimport Quickshell.Hyprland\n')
edit('services/LauncherState.qml', '    signal requested()', '''    signal requested()
    GlobalShortcut {
        appid: "quickintosh"
        name: "spotlight"
        description: "Open Spotlight"
        onPressed: { root.pendingAction = "spotlight"; root.requested() }
    }
    GlobalShortcut {
        appid: "quickintosh"
        name: "launchpad"
        description: "Open Launchpad"
        onPressed: root.openApplications()
    }''')

edit('ui/topbar/statusarea/spotlight/SpotlightWindow.qml', '    property var fileIndex:  []', '    property var fileIndex:  []\n    readonly property var lowercaseFileIndex: root.fileIndex.map(function(path) { return path.toLowerCase() })')
edit('ui/topbar/statusarea/spotlight/SpotlightWindow.qml', 'root.fileIndex[i].toLowerCase().indexOf(q)', 'root.lowercaseFileIndex[i].indexOf(q)')
# Reuse Settings instead of accumulating one full service stack per opening.
edit('settings.qml', 'import Quickshell\n', 'import Quickshell\nimport Quickshell.Io\n')
edit('settings.qml', '    id: root', '''    id: root
    IpcHandler {
        target: "settingsWindow"
        function open(page: string): void {
            if (page) {
                for (var i = 0; i < root.flatItems.length; i++) {
                    if (root.flatItems[i].component === page) { root.currentIndex = i; break }
                }
            }
            root.visible = false
            Qt.callLater(function() { root.visible = true })
        }
    }''')
(root/'services/SettingsLauncher.qml').write_text('''pragma Singleton
import Quickshell
import Quickshell.Io
import QtQuick
Singleton {
    id: root
    property string requestedPage: ""
    function open(page) {
        if (activateProc.running) return
        root.requestedPage = page || ""
        activateProc.running = true
    }
    Process {
        id: activateProc
        command: ["quickshell", "-p", Quickshell.shellDir + "/settings.qml", "ipc", "call", "settingsWindow", "open", root.requestedPage]
        stdout: StdioCollector {}
        stderr: StdioCollector {}
        onExited: function(code) {
            if (code === 0) return
            var cmd = ["quickshell", "-p", Quickshell.shellDir + "/settings.qml", "--no-duplicate", "--daemonize"]
            if (root.requestedPage) cmd = ["env", "QUICKINTOSH_PAGE=" + root.requestedPage].concat(cmd)
            Quickshell.execDetached(cmd)
        }
    }
}
''')
# Search reads the complete index from disk in its own process. The shell only
# lists the newest files for an empty query: 150 rows, after skipping at most
# 150 recent files that are already listed. Keep that much, not every path.
edit(spot,'    function applyIndexOutput(text) {','''    readonly property int fileIndexHead: 300
    function applyIndexOutput(text) {''')
edit(spot,'root.fileIndex = fresh.concat(kept)','root.fileIndex = fresh.concat(kept).slice(0, root.fileIndexHead)')
edit(spot,r'''[ -s \"$idx\" ] && cat \"$idx\" || echo __EMPTY__''',r'''[ -s \"$idx\" ] && head -n " + root.fileIndexHead + " \"$idx\" || echo __EMPTY__''')
edit(spot,r'''cut -d' ' -f2- | tee \"$idx\""''',r'''cut -d' ' -f2- > \"$idx\"; head -n " + root.fileIndexHead + " \"$idx\""''')
edit(spot,r'''"printf '%s\\n' \"$new\"; " +''',r'''"head -n " + root.fileIndexHead + " \"$idx\"; " +''')

# The kernel announces both ways the keyboard light changes: a program writing
# brightness, and the key handled by firmware through brightness_hw_changed.
# Follow those files instead of starting a shell and two programs every 300 ms.
# Drivers without the second file are still read on the timer, in process.
osd='ui/osd/OSD.qml'
s=(root/osd).read_text()
a=s.index('    Process {\n        id: _kbdInitProc');b=s.index('    Component.onCompleted: {',a)
(root/osd).write_text(s[:a]+'''    Process {
        id: _kbdInitProc
        command: ["sh", "-c", "name=$(ls /sys/class/leds/ | grep -i kbd | head -1); [ -n \\"$name\\" ] && echo \\"$name\\" && [ -e \\"/sys/class/leds/$name/brightness_hw_changed\\" ] && echo key"]
        stdout: StdioCollector {
            onStreamFinished: {
                const lines = text.trim().split("\\n")
                if (lines[0] === "") return
                const folder = "/sys/class/leds/" + lines[0]
                root._kbdNotifies = lines[1] === "key"
                root._kbdMaxPath  = folder + "/max_brightness"
                root._kbdPath     = folder + "/brightness"
                root._kbdFound    = true
            }
        }
    }

    property bool _kbdNotifies: false
    property real _kbdMax: 0
    function _readKbd() {
        const v = parseFloat(_kbdValue.text()) / root._kbdMax
        if (!(root._kbdMax > 0) || isNaN(v)) return
        if (root._lastKbdValue < 0) {
            root._lastKbdValue = v
            root.kbdBrtValue = v
        } else if (Math.abs(v - root._lastKbdValue) > 0.01) {
            root._kbdReady = true
            root._lastKbdValue = v
            root.kbdBrtValue = v
        }
    }

    FileView {
        path: root._kbdMaxPath
        printErrors: false
        onLoaded: { root._kbdMax = parseFloat(text()) || 0; root._readKbd() }
    }

    FileView {
        id: _kbdValue
        path: root._kbdPath
        printErrors: false
        watchChanges: true
        onFileChanged: reload()
        onLoaded: root._readKbd()
    }

    // Reading this file fails until the key is first used; only its changes matter.
    FileView {
        path: root._kbdNotifies ? root._kbdPath.replace(/brightness$/, "brightness_hw_changed") : ""
        preload: false
        printErrors: false
        watchChanges: true
        onFileChanged: _kbdValue.reload()
    }

    Timer {
        id: _kbdPoll
        interval: 300
        repeat:   true
        running:  root._kbdFound && !root._kbdNotifies
        onTriggered: _kbdValue.reload()
    }

'''+s[b:])
