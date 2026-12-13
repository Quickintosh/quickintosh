"""Resolve process artwork through the shell resolver with a shipped PNG fallback."""
from pathlib import Path
import sys,shutil
root=Path(sys.argv[1]);p=root/'rosa/panels/Procs.qml';s=p.read_text();s='import qs.services as NativeIcons\n'+s
a=s.index('    function icon(g) {');b=s.index('\n    function mem(',a)
s=s[:a]+'''    readonly property string fallbackIcon: Quickshell.shellDir + "/assets/icons/process-fallback.png"
    function icon(g) {
        if (!g) return fallbackIcon
        const e = root.entry(g)
        const candidates = [e ? e.icon : ""].concat(root.names(g))
        for (const name of candidates) {
            if (!name) continue
            const resolved = NativeIcons.IconResolver.forAppId(name) || NativeIcons.IconResolver.byName(name)
            if (resolved) return resolved
        }
        return fallbackIcon
    }
''' +s[b:]
s=s.replace('IconImage {','Image {').replace('implicitSize: 34','width:34; height:34; sourceSize:Qt.size(102,102); fillMode:Image.PreserveAspectFit; smooth:true; mipmap:true').replace('implicitSize: 76','width:76; height:76; sourceSize:Qt.size(228,228); fillMode:Image.PreserveAspectFit; smooth:true; mipmap:true')
s=s.replace('source: root.icon(ghost.g)','source: root.icon(ghost.g)\n                                onStatusChanged: if(status===Image.Error && source.toString()!==root.fallbackIcon)source=root.fallbackIcon').replace('source: root.icon(win.g)','source: root.icon(win.g)\n                                onStatusChanged: if(status===Image.Error && source.toString()!==root.fallbackIcon)source=root.fallbackIcon')
# Marker uses the exact rendered polyline, including scrolling and spline waves.
s=s.replace('                            function curve(vals, peak, fill) {', '                            readonly property var linePoints: graph.curve(graph.cpu, graph.cpuPeak, false)\n                            function lineY(x) {\n                                const points = linePoints\n                                if (!points.length) return height - 10\n                                for (let i=1;i<points.length;i++) {\n                                    const a=points[i-1], b=points[i]\n                                    if(x<=b.x) {\n                                        const t=Math.max(0,Math.min(1,(x-a.x)/Math.max(.0001,b.x-a.x)))\n                                        return a.y+(b.y-a.y)*t\n                                    }\n                                }\n                                return points[points.length-1].y\n                            }\n                            function curve(vals, peak, fill) {')
s=s.replace('PathPolyline { path: graph.curve(graph.cpu, graph.cpuPeak, false) }', 'PathPolyline { path: graph.linePoints }')
a=s.index('                                property real lvl: Math.min(1, last / graph.cpuPeak)')
b=s.index('                                color: Qt.lighter(win.tone, 1.3)',a)
s=s[:a]+'                                y: graph.lineY(x + width / 2) - height / 2\n'+s[b:]
p.write_text(s)
shutil.copyfile(Path(sys.argv[2]),root/'assets/icons/process-fallback.png')
