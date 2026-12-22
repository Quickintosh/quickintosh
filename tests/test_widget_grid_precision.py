"""Desktop widget placement grid precision (issue #6); offscreen Qt only."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
import test_qml_interface as qml

SOURCE=os.environ.get('QUICKINTOSH_TEST_SOURCE','')
ROOT=Path(__file__).resolve().parents[1]
MODULES=ROOT/'modules/quickintosh'

class Sources(unittest.TestCase):
    def test_placement_pass_runs_after_the_last_widget_state_rewrite(self):
        nix=(ROOT/'modules/rice.nix').read_text()
        tahoe=nix.index('${./quickintosh/tahoe-ui}/integrate.py $out')
        placement=nix.index('${./quickintosh/widgets/placement}/integrate.py $out')
        self.assertGreater(placement,tahoe)

    def test_widgets_settings_offer_a_localized_grid_choice(self):
        page=(MODULES/'settings-organization/WidgetsPage.qml').read_text()
        row=next(line for line in page.splitlines() if "I18n.tr('Placement Grid')" in line)
        self.assertIn("kind:'choice'",row)
        self.assertIn("choices:['Coarse','Fine','Finer']",row)
        self.assertIn("['coarse','fine','finer']",row)
        self.assertIn('WidgetState.widgetGrid',row)
        authored={}
        for line in (MODULES/'localization/authored.tsv').read_text().splitlines():
            if line and not line.startswith('#'):
                key,pt,es=line.split('|');authored[key]=(pt,es)
        for key in ['Placement Grid','Coarse','Fine','Finer']:
            self.assertIn(key,authored)
            self.assertTrue(all(authored[key]),key)

@unittest.skipUnless(qml.QS and SOURCE,'Set QUICKINTOSH_TEST_SOURCE to a built shell and QUICKINTOSH_TEST_QS')
class GridPrecision(unittest.TestCase):
    def test_finer_default_grid_keeps_widgets_apart_and_saved_positions(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);services=root/'services';services.mkdir()
            shutil.copyfile(Path(SOURCE)/'services/WidgetState.qml',services/'WidgetState.qml')
            stubs={
                'AppearanceState':"property color iconColor:'#0088ff'",
                'DesktopFiles':'property var layout:[]',
                'ShellConfig':"property bool ready:false;property var options:({spotlight:{indexing:{wallpaperDir:''}}})",
                'WidgetRegistry':"function resolve(w){return w} function sizesOf(t,v){return ['s','m','l']} property var sizeLabels:({s:'Small'})",
                'I18n':'function tr(s){return s}',
            }
            for name,body in stubs.items():
                (services/f'{name}.qml').write_text('pragma Singleton\nimport QtQuick\nimport Quickshell\nSingleton{'+body+'}')
            (services/'qmldir').write_text('module qs.services\nsingleton WidgetState WidgetState.qml\n'+''.join(f'singleton {n} {n}.qml\n' for n in stubs))
            p=services/'WidgetState.qml';p.write_text(p.read_text().replace('Quickshell.env("HOME")',repr(directory)))
            core=root/'.config/quickintosh/core';core.mkdir(parents=True)
            # A layout saved by the coarse grid, without any grid preference.
            (core/'widgets.json').write_text(json.dumps({'desktop':[{'id':'a','type':'image','size':'s','x':167,'y':167}],'notifCenter':[]}))
            result=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
import qs.services
Scope {
 property int phase:0
 property int waited:0
 function overlap(a,b){const da=WidgetState.desktopSize(a),db=WidgetState.desktopSize(b)
  return a.x<b.x+db.w && a.x+da.w>b.x && a.y<b.y+db.h && a.y+da.h>b.y}
 function fail(code,...detail){console.error('GRID_FAIL',code,JSON.stringify(detail));Qt.exit(code)}
 Timer{interval:200;running:true;repeat:true;onTriggered:{
  if(phase>0){if(++phase>4){console.log('GRID_PRECISION_OK');Qt.quit()}return}
  WidgetState.areaWidth=1280;WidgetState.areaHeight=800
  let a=WidgetState.entryOf('desktop','a')
  if(!a && ++waited<10)return
  if(!a || a.x!==167 || a.y!==167)return fail(31,a,WidgetState.desktop,WidgetState.filePath)
  if(WidgetState.widgetGrid!=='fine' || WidgetState.placementStep!==16 || WidgetState.step!==167)return fail(32,WidgetState.widgetGrid,WidgetState.placementStep)
  // Widget dimensions still come from the cell.
  const small=WidgetState.sizeOf('s'),medium=WidgetState.sizeOf('m')
  if(small.w!==153 || medium.w!==320)return fail(33,small,medium)
  WidgetState.moveWidget('a',181,90,false);a=WidgetState.entryOf('desktop','a')
  if(a.x!==176 || a.y!==96 || a.freePosition)return fail(34,a)
  WidgetState.widgetGrid='finer'
  if(WidgetState.placementStep!==4)return fail(35,WidgetState.placementStep)
  WidgetState.moveWidget('a',181,89,false);a=WidgetState.entryOf('desktop','a')
  if(a.x!==180 || a.y!==88)return fail(36,a)
  WidgetState.widgetGrid='coarse'
  WidgetState.moveWidget('a',181,90,false);a=WidgetState.entryOf('desktop','a')
  if(a.x!==167 || a.y!==167)return fail(37,a)
  WidgetState.widgetGrid='unknown'
  if(WidgetState.placementStep!==16)return fail(38,WidgetState.placementStep)
  WidgetState.widgetGrid='fine'
  // A drop onto another widget moves to the nearest free fine position that
  // keeps the standard gap.
  WidgetState.desktop=[{id:'a',type:'image',size:'s',x:160,y:160},{id:'b',type:'clock',size:'s',x:700,y:500}]
  WidgetState.moveWidget('b',200,170,false)
  a=WidgetState.entryOf('desktop','a');let b=WidgetState.entryOf('desktop','b')
  if(a.x!==160 || a.y!==160)return fail(39,a)
  if(overlap(a,b) || b.x!==336 || b.y!==176)return fail(40,b)
  // Control still places freely and exactly.
  WidgetState.moveWidget('b',17,23,true);b=WidgetState.entryOf('desktop','b')
  if(b.x!==17 || b.y!==23 || !b.freePosition)return fail(41,b)
  // Gallery drops use the same grid and never overlap.
  WidgetState.desktop=[]
  let drop=WidgetState.snap({type:'clock',size:'s'},181,90,false)
  if(drop.x!==176 || drop.y!==96)return fail(42,drop)
  WidgetState.desktop=[{id:'a',type:'image',size:'s',x:160,y:160}]
  drop=WidgetState.snap({type:'clock',size:'s'},200,170,false)
  if(overlap(Object.assign({type:'clock',size:'s'},drop),WidgetState.desktop[0]) || drop.x!==336 || drop.y!==176)return fail(43,drop)
  drop=WidgetState.snap({type:'clock',size:'s'},17,23,true)
  if(drop.x!==17 || drop.y!==23)return fail(44,drop)
  // Automatic placement keeps whole cells, then uses the finer grid when full.
  WidgetState.desktop=[{id:'a',type:'image',size:'s',x:7,y:0}]
  WidgetState.addWidget('desktop','clock','s','','auto')
  b=WidgetState.desktop.find(w=>w.type==='clock')
  if(!b || b.x!==7 || b.y!==167)return fail(45,WidgetState.desktop)
  WidgetState.areaWidth=330;WidgetState.areaHeight=200
  WidgetState.desktop=[{id:'a',type:'image',size:'s',x:7,y:0}]
  WidgetState.addWidget('desktop','clock','s','','auto')
  b=WidgetState.desktop.find(w=>w.type==='clock')
  if(!b || b.x!==176 || b.y!==0 || overlap(b,WidgetState.desktop[0]))return fail(46,WidgetState.desktop)
  // The finest grid stays responsive on a large, crowded display.
  WidgetState.widgetGrid='finer';WidgetState.areaWidth=2560;WidgetState.areaHeight=1440
  const icons=[];for(let c=0;c<14;c++)for(let r=0;r<12;r++)icons.push({x:4+c*120,y:44+r*120,w:120,h:120})
  DesktopFiles.layout=icons;WidgetState.desktop=[]
  const started=Date.now()
  for(let n=0;n<20;n++)drop=WidgetState.snap({type:'clock',size:'l'},300+n,300,false)
  const elapsed=Date.now()-started
  if(drop.x!==1696 || drop.y!==300 || elapsed>400)return fail(47,drop,elapsed)
  DesktopFiles.layout=[]
  phase=1
 }}
}''')
            self.assertIn('GRID_PRECISION_OK',result)
            saved=json.loads((core/'widgets.json').read_text())
            self.assertEqual(saved.get('widgetGrid'),'finer',saved)

    def test_gallery_preview_follows_control_free_placement(self):
        layer=(Path(SOURCE)/'ui/desktop/DesktopLayer.qml').read_text()
        start=layer.index('readonly property var dragSpec:WidgetState.galleryDrag')
        preview=layer[start:layer.index('WidgetView{',start)]
        self.assertIn('dragSpec.free',preview)
        self.assertEqual(preview.count('WidgetState.snap('),1)

    def test_settings_page_exposes_grid_choice(self):
        page=(Path(SOURCE)/'ui/settings/pages/WidgetsPage.qml').read_text()
        self.assertIn("I18n.tr('Placement Grid')",page)
        for lang,expected in [('pt_BR','Grade de posicionamento'),('es','Cuadrícula de colocación')]:
            table=json.loads((Path(SOURCE)/'assets/i18n'/f'{lang}.json').read_text())
            self.assertEqual(table.get('Placement Grid'),expected)
            for key in ['Coarse','Fine','Finer']:self.assertIn(key,table)

if __name__=='__main__':unittest.main()
