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
p.write_text(s)
shutil.copyfile(Path(__file__).parent/'island-shelf/icons/review/applications-a.png',root/'assets/icons/process-fallback.png')
