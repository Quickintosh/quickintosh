"""Compare top results and original entry identities inside Qt's JavaScript engine."""
from pathlib import Path
import tempfile
import unittest

import test_qml_interface as qml


@unittest.skipUnless(qml.QS, "requires QuickShell")
class Ranking(unittest.TestCase):
    def test_results_and_calls(self):
        directory = qml.ROOT / "modules/quickintosh/spotlight-search"
        original = (qml.ROOT / "upstream/quickintosh/ui/topbar/statusarea/spotlight/SpotlightWindow.qml").read_text()

        def baseline(prefix, limit):
            start = original.index(prefix) + prefix.index("DesktopEntries")
            end = original.index(f".slice(0, {limit})", start) + len(f".slice(0, {limit})")
            return original[start:end].replace("DesktopEntries.applications.values", "apps")

        program = """import QtQuick
import Quickshell
import "ApplicationSearch.js" as Ranking
Scope {
 id:root
 property var appUsage: ({})
 function before(apps, t, tl, n) {return n===5 ? UNIFIED : CATEGORY}
 function after(apps, t, tl, n) {return Ranking.matches(apps,tl,n===5 ? root.appUsage : null,n)}
 Component.onCompleted:{
    const names = ["Editor","Terminal","Mail","Mail","Éditeur","视频","Çalışma","Apple","Map","mail"]
    const apps = []
    for(let i=0;i<600;i++) {
        const name=names[i%names.length]+(i%7)
        apps.push({name, id:i, execute:function(){return i}})
        root.appUsage[name] = i%13
    }
    const queries=["A","m","MAIL","É","视频","alış","1","EDITOR","a2","zzz","M"]
    for(const n of [5,12]) for(const t of queries) {
        const tl=t.toLowerCase()
        const a=before(apps,t,tl,n), b=after(apps,t,tl,n)
        if(a.length!==b.length || a.some((app,i)=>app!==b[i] || app.id!==b[i].execute())){
            console.error("ORDER",t,n,JSON.stringify(a.map(x=>[x.id,x.name,x.execute()])),JSON.stringify(b.map(x=>[x.id,x.name,x.execute()])),a[0]===b[0]);Qt.callLater(()=>Qt.exit(2));return
        }
    }
    const game={id:"org.quickintosh.QuickGaming", name:"QuickGaming", execute:function(){return "gaming"}}
    for (const term of ["quickg", "quick gaming", "jogos", "juegos", "games", "game library", "biblioteca de jogos"]) {
        const found=after([game],term,term,12)
        if(found.length!==1 || found[0]!==game || found[0].execute()!=="gaming"){
            console.error("APPLICATION",term);Qt.callLater(()=>Qt.exit(2));return
        }
    }
    for(let pair=0;pair<6;pair++) {
        for(const label of (pair%2 ? ["after","before"] : ["before","after"])) {
            const method=label==="before" ? before : after
            const start=Date.now()
            for(let repeat=0;repeat<3;repeat++) for(const n of [5,12])
                for(const t of queries) method(apps,t,t.toLowerCase(),n)
            console.log("RANK_MS", pair, label, Date.now()-start)
        }
    }
    console.log("RANKING_OK")
    Qt.callLater(Qt.quit)
 }
}"""
        program = program.replace("UNIFIED", baseline("? DesktopEntries.applications.values\n", 5))
        program = program.replace("CATEGORY", baseline("return DesktopEntries.applications.values\n", 12))
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "ApplicationSearch.js").write_text((directory / "ApplicationSearch.js").read_text())
            output = qml.Interface.run_qml(self, folder, program)
        self.assertIn("RANKING_OK", output)
        print("\n".join(line for line in output.splitlines() if "RANK_MS" in line))
