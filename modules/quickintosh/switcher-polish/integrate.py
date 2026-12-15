"""Tahoe app-switcher foreground geometry; preserve the existing glass material."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);p=root/'ui/switcher/WindowSwitcher.qml';s=p.read_text()
def change(before,after):
 global s
 assert before in s,before[:90]
 s=s.replace(before,after,1)
change('Math.max(52, Math.min(96, (maxWidth - 40) / Math.max(1, count)))','Math.max(1, Math.min(116, (maxWidth - 48) / Math.max(1, count)))')
change('readonly property real iconSize: cell * 0.7','readonly property real iconSize: cell * (108/116)')
change('implicitWidth: count * cell + 40','implicitWidth: Math.min(maxWidth,count * cell + 48)')
change('implicitHeight: cell + 78','implicitHeight: cell + 48')
change('anchors.topMargin: 18','anchors.topMargin: 20')
change('anchors.margins: 3','anchors.margins: 5')
change('radius: 20\n                                color: "#33ffffff"','radius: Math.min(28,win.cell*.25)\n                                color: Theme.isLight ? "#30000000":"#3fffffff"')
change('sourceSize.width: 128\n                                sourceSize.height: 128','sourceSize: Qt.size(Math.ceil(win.iconSize*(win.screen?.devicePixelRatio || 1)),Math.ceil(win.iconSize*(win.screen?.devicePixelRatio || 1)))')
# One caption follows the selected application, instead of a panel-centered footer.
a=s.index('                CFText {',s.index('                    id: row'))
b=s.index('\n                }',a)+len('\n                }')
s=s[:a]+'''                Text {
                    id:selectedCaption;objectName:"switcher-selected-label"
                    x:Math.max(8,Math.min(parent.width-width-8,row.x+root.index*win.cell+(win.cell-width)/2))
                    y:row.y+win.cell+3
                    width:Math.min(parent.width-16,Math.max(win.cell,labelMetrics.advanceWidth+8))
                    horizontalAlignment:Text.AlignHCenter
                    elide:Text.ElideRight
                    color:Theme.textPrimary
                    font.family:"SF Pro Text";font.pixelSize:13;font.weight:Font.DemiBold
                    text:root.apps[root.index]?.name || ""
                    textFormat:Text.PlainText
                    TextMetrics{id:labelMetrics;font:selectedCaption.font;text:selectedCaption.text}
                }''' +s[b:]
change('import QtQuick\n','import QtQuick\nimport qs.tahoedock as Dock\n')
# Start the asynchronous catalog read when the switcher is created.
change('    id: root', '''    id: root
    readonly property var appCatalog: AppRegistry.entries''')
change('            var cls = t.appId || ""', r'''            var h = root.hyprFor(t)
            var ipc = h && h.lastIpcObject ? h.lastIpcObject : {}
            var game = [t.appId, ipc.class, ipc.initialClass].find(id => /^steam_app_\d+$/i.test(id || ""))
            var process = AppRegistry.clients[String(ipc.pid)]
            var cls = game || t.appId || ipc.class || ""
            var steam = !!game || /^steam_app_/i.test(process?.key || "")''')
a=s.index('            var entry = DesktopEntries.heuristicLookup(cls)')
b=s.index('            seen[cls] = out.length',a)
s=s[:a]+'''            var entry = (game && root.appCatalog[game.toLowerCase()]) || process || AppRegistry.lookup(cls)
            var icon = Dock.DockIcons.forApp(entry)
            if (!icon) icon = IconResolver.byName(cls) || IconResolver.byName(cls.toLowerCase())
            var fallback = (steam && Dock.DockIcons.byName("steam")) || IconResolver.generic()
            if (!icon) icon = fallback
''' +s[b:]
change('                icon: icon,','                icon: icon, fallback: fallback,')
change('source: cellItem.modelData.icon','''property bool failed: false
                                source: failed ? cellItem.modelData.fallback : cellItem.modelData.icon
                                onStatusChanged: if (status === Image.Error) failed = true
                                mipmap: true''')
if p.is_symlink():p.unlink()
else:p.chmod(p.stat().st_mode|0o200)
p.write_text(s)
