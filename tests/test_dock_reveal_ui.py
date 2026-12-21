"""Exercise the Dock's Grid and slot sizing in private, offscreen Qt Quick."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

RUNNER = os.environ.get('QUICKINTOSH_TEST_QMLTESTRUNNER') or shutil.which('qmltestrunner')
DOCK = Path(__file__).resolve().parents[1] / 'modules/quickintosh/dock'


@unittest.skipUnless(RUNNER, 'qmltestrunner required')
class DockReveal(unittest.TestCase):
    def test_slots_remain_positioned_while_hidden(self):
        directory = Path(os.environ.get('QUICKINTOSH_TEST_DOCK', DOCK))
        source = (directory / 'TahoeDockSurface.qml').read_text()
        grid = source[source.index('   Grid {\n    id:tiles'):source.index('      DockTile {', source.index('   Grid {\n    id:tiles'))]
        grid = grid.replace('RenderPolicy.ShellMotion.duration(180)', '180')
        tile = (directory / 'DockTile.qml').read_text()
        dimensions = '\n'.join(line for line in tile.splitlines() if line.startswith((' width:', ' height:')))
        fixture = '''import QtQuick
import QtTest
Item {
 id:root; width:600; height:600
 property bool vertical:false
 property int actualSize:48
 property var metrics:({gap:3})
 property var entries:[1,2,3,4]
 property int hoveredIndex:-1
 property bool dockDragging:false
 property var lensLayout:({offsets:[0,0,0,0]})
 property int selectedSlot:-1
 function menu(entry,index){selectedSlot=index}
 QtObject{id:resizeArea; property bool resizing:false}
 QtObject{id:dockSlideX; property bool running:false}
 QtObject{id:dockSlideY; property bool running:false}
 ListModel {
  id:entryModel; dynamicRoles:true
  Component.onCompleted:{for(const kind of ['app','app','separator','app']) append({payload:{kind:kind}})}
 }
 Item {
  id:dock; anchors.fill:parent; property bool shown:true; visible:shown
''' + grid + '''
      Item {
       id:tile; visible:slot.modelData.kind!=='separator'
       property bool dragging:false
       property bool vertical:root.vertical
       property int iconSize:root.actualSize
''' + dimensions + '''
      }
     }
    }
   }
 }
 TestCase {
  name:'DockReveal'; when:windowShown
  function test_reveal_data(){return [{tag:'horizontal',side:false},{tag:'vertical',side:true}]}
  function test_reveal(data){
   dock.shown=true
   root.vertical=data.side
   const slide=data.side ? dockSlideX : dockSlideY
   wait(250)
   const separator=tiles.children[2]
   const click=(button)=>mouseClick(separator,separator.width/2,separator.height/2,button)
   root.selectedSlot=-1
   click(Qt.LeftButton)
   compare(root.selectedSlot,-1)
   resizeArea.resizing=true
   click(Qt.RightButton)
   compare(root.selectedSlot,-1)
   resizeArea.resizing=false
   click(Qt.RightButton)
   compare(root.selectedSlot,2)
   const last=tiles.children[3]
   const pos=()=>data.side ? last.y:last.x
   const span=()=>data.side ? tiles.implicitHeight:tiles.implicitWidth
   const initial=pos(), extent=span()
   verify(initial>100)
   for(let cycle=0;cycle<3;cycle++){
    dock.shown=false
    wait(220)
    compare(span(),extent)
    compare(pos(),initial)
    slide.running=true
    dock.shown=true
    for(let frame=0;frame<10;frame++){
     wait(16)
     compare(pos(),initial)
     compare(span(),extent)
     verify(!tiles.move.enabled)
    }
    slide.running=false
    verify(tiles.move.enabled)
    resizeArea.resizing=true
    verify(!tiles.move.enabled)
    resizeArea.resizing=false
   }
  }
 }
}'''
        with tempfile.TemporaryDirectory(prefix='dock-reveal-') as tmp:
            (Path(tmp) / 'tst_reveal.qml').write_text(fixture)
            env = dict(HOME=tmp, XDG_RUNTIME_DIR=tmp, QT_QPA_PLATFORM='offscreen',
                       QT_QUICK_BACKEND='software', DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',
                       QML_IMPORT_PATH=str(Path(RUNNER).parent.parent / 'lib/qt-6/qml'))
            result = subprocess.run([RUNNER, '-input', tmp], env=env, text=True,
                                    capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
