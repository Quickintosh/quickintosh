"""Exercise the real Workshop service with a fake Steam executable and isolated catalog."""
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_qml_interface as qml

SERVICES = Path(__file__).resolve().parents[1] / 'shell/src/services'


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS')
class WorkshopRemoval(unittest.TestCase):
    def test_only_confirmed_removals_change_wallpapers(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
            'HOME': tmp, 'XDG_CACHE_HOME': tmp, 'DBUS_SESSION_BUS_ADDRESS': 'unix:path=/nonexistent'
        }):
            root = Path(tmp)
            services = root/'services'
            services.mkdir()
            (services/'qmldir').write_text('module qs.services\n' + ''.join(
                f'singleton {name} {name}.qml\n' for name in ('WorkshopWallpapers','WallpaperSettings','I18n')))
            (services/'WorkshopWallpapers.qml').write_text(
                (SERVICES/'WorkshopWallpapers.qml').read_text().replace('@@quickLookPython@@/bin/python3',sys.executable))
            (services/'I18n.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject { function tr(s){return s} }')
            (services/'WallpaperSettings.qml').write_text('''pragma Singleton
import QtQuick
QtObject {
    property QtObject options: QtObject {
        property var pendingWorkshopRemoval:[]
        property var engineFolders:[]
        property var perDisplay:({"A":{path:"/base/preview.jpg"},"B":{path:"/other/preview.jpg"}})
        property string path:"/preset/preview.jpg"
        property var engine:({path:{path:"/preset",preview:path,dependency:"15"}})
        property var favorites:["/base","/other"]
        property var playlist:[{path:"/other"},{path:"/base"},{path:"/preset",dependency:"15"}]
    }
    function set(name,key,v){
        if(!name) options[key]=v
        else options.perDisplay[name][key]=v
    }
    function favorite(path){options.favorites=options.favorites.filter(v=>v!==path)}
}''')
            tools=root/'tools/engine'
            tools.mkdir(parents=True)
            (tools/'catalog.py').write_text("""print('[{"id":"15","section":"workshop","path":"/base","version":"1"}]')""")
            steam=root/'quickintosh/engine/package/bin/steam-host'
            steam.parent.mkdir(parents=True)
            steam.write_text(f'#!{sys.executable}\n'+'''import sys,json
request=json.loads(sys.argv[2])
assert request['action']=='unsubscribe'
print(json.dumps({'removed':'15'} if request['id']=='15' else {'error':'denied'}))
''')
            steam.chmod(0o700)
            output=qml.Interface.run_qml(self,tmp,'''import QtQuick
import Quickshell
import qs.services
Scope {
    id:root
    property var service:WorkshopWallpapers
    property var prefs:WallpaperSettings.options
    Component.onCompleted:{
        service.prepared=true
        service.catalog=[{id:"15",section:"workshop",path:"/base",version:"1"},
            {id:"16",section:"workshop",path:"/preset",dependency:"15",version:"1"}]
        service.results=[{id:"15",subscribed:true}]
        service.unsubscribe("16")
    }
    Timer {
        property int step:0
        running:true;repeat:true;interval:100
        onTriggered:{
            if(root.service.busy)return
            if(!step++){
                if(root.service.status!=="denied" || root.prefs.playlist.length!==3 || root.service.projects.length!==2)
                    throw Error("rejected request changed library")
                root.service.unsubscribe("15")
                return
            }
            if(root.service.projects.length || root.service.results[0].subscribed ||
                root.prefs.favorites.join()!=="/other" || root.prefs.playlist.length!==1 ||
                root.prefs.perDisplay.B.path!=="/other/preview.jpg" || root.prefs.engine.path ||
                !root.prefs.perDisplay.A.path.endsWith("daniel-leone.jpg") || root.prefs.perDisplay.A.path!==root.prefs.path)
                throw Error("bad removal state")
            root.service.restore("15")
            if(root.service.projects.length!==1)throw Error("resubscribe")
            console.log("REMOVAL_OK")
            Qt.quit()
        }
    }
    Timer {interval:4000;running:true;onTriggered:Qt.quit()}
}''')
            self.assertIn('REMOVAL_OK',output)
            self.assertNotIn('TypeError',output)


if __name__=='__main__':
    unittest.main()
