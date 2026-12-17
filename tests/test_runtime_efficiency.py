"""Offscreen policy checks against the built geometry tracker, without host IPC."""
from pathlib import Path
import os,tempfile,unittest
from unittest.mock import patch
import test_qml_interface as qml
SOURCE=os.environ.get('QUICKINTOSH_TEST_SOURCE','')
@unittest.skipUnless(SOURCE and qml.QS,'Set QUICKINTOSH_TEST_SOURCE/QUICKINTOSH_TEST_QS')
class Efficiency(unittest.TestCase):
 def run_tracker(self,body,command='printf "[]"'):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);services=root/'services';services.mkdir();bin=root/'bin';bin.mkdir()
   fake=bin/'hyprctl';fake.write_text('#!/bin/sh\n'+command+'\n');fake.chmod(0o700)
   (services/'RenderingState.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property int geometryFps:0;property bool geometryAvailable:false;function updateGeometry(){}}')
   (services/'qmldir').write_text('module qs.services\nsingleton Hyprland Hyprland.qml\nsingleton RenderingState RenderingState.qml\n')
   (services/'Hyprland.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property int calls:0;property var toplevels:({values:[]});property var monitors:({values:[]});function refreshToplevels(){calls++}function refreshMonitors(){}signal rawEvent(var event)}')
   source=(Path(SOURCE)/'components/glass/GlassTracker.qml').read_text().replace('pragma Singleton','',1).replace('Singleton {','Scope {',1).replace('import Quickshell.Hyprland','import qs.services')
   (root/'Tracker.qml').write_text(source)
   # Outside a bundled session its reads use the command, here a counting hyprctl.
   (root/'CompositorQuery.qml').write_text((Path(SOURCE)/'services/CompositorQuery.qml').read_text().replace('import Quickshell.Hyprland','import qs.services'))
   with patch.dict(os.environ,{'QUICKINTOSH_ISOLATED':'0','PATH':str(bin)+':'+os.environ['PATH']}):
    return qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
import qs.services
Scope{
 Tracker{id:tracker}
 property int stage:0
'''+body+'\n}')
 def test_capture_registration_shares_only_its_own_query(self):
  source=(Path(SOURCE)/'components/glass/GlassWindows.qml').read_text()
  sync=source.split('function syncInventory()',1)[1].split('onCapturingChanged:',1)[0]
  output=self.run_tracker('''
 id:root
 property bool inventoryHeld:false
 property bool capturing:false
 property int requiredSnapshot:0
 function syncInventory()'''+sync.replace('GlassTracker.', 'tracker.')+'''
 property int previous:0
 Timer{interval:250;running:true;repeat:true;onTriggered:{
  if(stage>0){
   const count=tracker.clientQueries-previous
   console.log("REGISTRATION",stage,count,requiredSnapshot,tracker.snapshotSerial)
   if(count!==(stage===3?2:1) || tracker.snapshotSerial<requiredSnapshot || requiredSnapshot<=previous){Qt.exit(9);return}
   capturing=false;syncInventory()
  }
  if(stage===3){console.log("CAPTURE_REQUEST_OK");Qt.quit();return}
  tracker.captureIdleInterval=60000
  tracker.precisionUsers=stage===1?1:0
  previous=tracker.clientQueries
  tracker.clientsUpdated=0
  capturing=true;syncInventory();syncInventory()
  if(stage===2)tracker.captureSnapshot()
  stage++
 }}
''')
  self.assertIn('CAPTURE_REQUEST_OK',output)
 def test_quicklook_requests_one_snapshot_even_with_native_precision(self):
  source=(Path(SOURCE)/'services/QuickLookState.qml').read_text()
  action=source.split('id:backgroundRefresh;',1)[1].split('if(root.opened){',1)[1].split('}',1)[0]
  output=self.run_tracker('''
 property int previous:0
 Timer{interval:250;running:true;repeat:true;onTriggered:{
  if(stage>0){
   console.log("PREVIEW_REQUESTS",stage,tracker.clientQueries-previous)
   if(tracker.clientQueries!==previous+1){Qt.exit(9);return}
  }
  if(stage===3){console.log("PREVIEW_INVENTORY_OK");Qt.quit();return}
  tracker.precisionUsers=stage===1?1:0
  tracker.fast=stage===2
  tracker.clientsUpdated=0
  previous=tracker.clientQueries
  '''+action.replace('GlassTracker.', 'tracker.')+'''
  stage++
 }}
''')
  self.assertIn('PREVIEW_INVENTORY_OK',output)
 def test_focus_pairs_preserve_independent_requests(self):
  for subscription in ('inventoryUsers', 'captureUsers'):
   with self.subTest(subscription=subscription):
    self.check_focus_pairs(subscription)

 def check_focus_pairs(self,subscription):
  output=self.run_tracker('''
 property int lastCount:0
 function focus(v2=false){ Hyprland.rawEvent({name:v2?'activewindowv2':'activewindow'}) }
 Timer{interval:120;running:true;repeat:true;onTriggered:{
  if(stage===0){tracker.captureIdleInterval=60000;tracker.inventoryUsers=1;stage++;return}
  if(stage>1){
   const delta=tracker.clientQueries-lastCount
   console.log('FOCUS_QUERIES',stage,delta)
   if(delta!==((stage===4 || stage===5 || stage===6)?2:1)){Qt.exit(7);return}
  }
  lastCount=tracker.clientQueries
  switch(stage++){
   case 1:focus();focus(true);break
   case 2:focus(true);break
   case 3:focus();focus(true);focus();focus(true);break
   case 4:focus();Hyprland.rawEvent({name:'windowtitle'});focus(true);break
   case 5:focus();Qt.callLater(function(){focus(true)});break
   case 6:focus();break
   default:console.log('FOCUS_INVENTORY_OK');Qt.quit()
  }
 }}
'''.replace('tracker.inventoryUsers=1', 'tracker.'+subscription+'=1'))
  self.assertIn('FOCUS_INVENTORY_OK',output)
 def test_failed_focus_read_still_retries(self):
  output=self.run_tracker("""
 Timer{interval:150;running:true;repeat:true;onTriggered:{
  if(stage===0){tracker.captureIdleInterval=60000;tracker.inventoryUsers=1;stage++;return}
  if(stage===1){
   Hyprland.rawEvent({name:'activewindow'})
   Hyprland.rawEvent({name:'activewindowv2'})
   stage++;return
  }
  if(tracker.clientQueries!==3 || tracker.clientsSnapshot.length!==1){Qt.exit(8);return}
  console.log('RETRY_OK');Qt.quit()
 }}
""", """
case "$1" in
 clients)
  if [ ! -e "$0.first" ]; then touch "$0.first"; printf '[]'
  elif [ ! -e "$0.failed" ]; then touch "$0.failed"; printf 'invalid'
  else printf '[{"pid":42}]'; fi ;;
 *) printf '[]' ;;
esac
""")
  self.assertIn('RETRY_OK',output)
 def test_stationary_inventory_does_not_republish_or_refresh_native_models(self):
   output=self.run_tracker('''
 property int publications:0
 Connections{target:tracker;function onClientsSnapshotChanged(){publications++}}
 Timer{interval:180;running:true;repeat:true;onTriggered:{
  if(stage<3){tracker.clientsUpdated=0;tracker.refreshWindows();stage++;return}
  if(Hyprland.calls!==1 || publications!==1){console.error('IDLE_REFRESH_FAILED',Hyprland.calls,publications);Qt.exit(2);return}
  tracker.precisionUsers=1;tracker.refreshWindows();if(Hyprland.calls!==2){Qt.exit(3);return}
  tracker.precisionUsers=0;tracker.fast=true;tracker.refreshWindows();if(Hyprland.calls!==3){Qt.exit(4);return}
  const base={address:'0x1',pid:1,at:[0,0],size:[100,100],workspace:{id:1},monitor:0,fullscreen:0}
  const moved=Object.assign({},base,{at:[10,0]}),full=Object.assign({},base,{fullscreen:2})
  if(tracker.geometrySignature([base])===tracker.geometrySignature([moved]) || tracker.geometrySignature([base])===tracker.geometrySignature([full])){Qt.exit(5);return}
  console.log('IDLE_NATIVE_COALESCING_AND_FAST_PATH_OK');Qt.quit()
 }}
''')
   self.assertIn('IDLE_NATIVE_COALESCING_AND_FAST_PATH_OK',output)
 def test_closed_capture_source_is_detached_and_never_restarted(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);services=root/'services';services.mkdir();testing=root/'testing';testing.mkdir()
   stubs={
    'Hyprland':'property var toplevels:[];property var monitors:({values:[]})',
    'GlassTracker':"property var monitorSnapshots:[{name:'TEST',id:0,x:0,y:0,width:1280,height:720,scale:1,activeWorkspace:{id:1},specialWorkspace:{id:0}}];property var clientsSnapshot:[];property int captureMargin:200;property int snapshotSerial:0;property int transitionEpoch:0;property bool captureBlocked:false;property bool workspaceTextureTransition:false;property int captureUsers:0;property bool closing:false;property string closingAddress:'';function captureSnapshot(){return 0}",
    'RenderingState':'property var geometry:({});property int glassFps:0;property bool geometryAvailable:false',
    'ShellMotion':'property var effectsCurve:[.2,0,0,1,1,1];function duration(ms){return ms}',
   }
   for name,body in stubs.items():(services/(name+'.qml')).write_text('pragma Singleton\nimport QtQuick\nQtObject{'+body+'}')
   (services/'qmldir').write_text('module qs.services\n'+''.join('singleton '+name+' '+name+'.qml\n' for name in stubs))
   (testing/'qmldir').write_text('module qs.testing\nsingleton Registry Registry.qml\nScreencopyView ScreencopyView.qml\n')
   (testing/'Registry.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property var viewer:null}')
   (testing/'ScreencopyView.qml').write_text('import QtQuick\nimport qs.testing\nItem{property var captureSource:null;property bool live:false;readonly property bool hasContent:captureSource!==null;signal stopped();function captureFrame(){}Component.onCompleted:Registry.viewer=this}')
   (root/'GlassWindows.qml').write_text((Path(SOURCE)/'components/glass/GlassWindows.qml').read_text().replace('import Quickshell.Wayland','import qs.testing').replace('import Quickshell.Hyprland','import qs.services'))
   (root/'CaptureGate.qml').write_text((Path(SOURCE)/'components/glass/CaptureGate.qml').read_text())
   fixture='''import QtQuick
import Quickshell
import qs.services
import qs.testing as Testing
Scope{
 QtObject{id:source;signal closed()}
 FloatingWindow{implicitWidth:220;implicitHeight:220;GlassWindows{id:glass;monitorName:'TEST';region:Qt.rect(0,0,200,200)}}
 property int step:0
 Timer{interval:100;running:true;repeat:true;onTriggered:{
  if(step===0){Hyprland.toplevels=[{wayland:source,address:'0x1',workspace:{id:1},lastIpcObject:{address:'0x1',pid:1,monitor:0,workspace:{id:1},at:[0,0],size:[100,100],mapped:true}}];step++;return}
  const view=Testing.Registry.viewer
  if(!view){console.error('NO_VIEW',Hyprland.toplevels.length,glass.children.length);Qt.exit(5);return}
  if(step===1){if(view.captureSource!==source || !view.live){console.error('CAPTURE_NOT_STARTED');Qt.exit(6);return}glass.capturing=false;step++;return}
  if(step===2){if(view.live || view.captureSource!==null){console.error('HIDDEN_CAPTURE_STILL_ATTACHED');Qt.exit(8);return}RenderingState.geometry={'1':{at:[50,0],size:[100,100],clip:[0,0,1280,720],visible:true,opacity:1}};step++;return}
  if(step===3){if(Object.keys(glass.motionGeometry).length || view.x!==0 || view.live){console.error('HIDDEN_CAPTURE_CONSUMED_MOTION');Qt.exit(11);return}glass.capturing=true;step++;return}
  if(step===4){if(!view.live || view.captureSource!==source){Qt.exit(9);return}RenderingState.geometry={'1':{at:[-50,10],size:[120,100],clip:[-100,0,1000,720],clipActive:true,visible:true,opacity:1}};step++;return}
  if(step===5){if(view.x+view.parent.x!==-50*glass.coordinateScale || view.y+view.parent.y!==10*glass.coordinateScale || view.width!==120*glass.coordinateScale || view.parent.width!==1000*glass.coordinateScale || !view.parent.clip){console.error('RENDERED_VIEWPORT_GEOMETRY_FAILED',view.x,view.y,view.width,view.parent.x,view.parent.y,view.parent.width,JSON.stringify(view.parent.rendered));Qt.exit(10);return}RenderingState.geometryAvailable=true;RenderingState.geometry={};step++;return}
  if(step===6){if(!view.onScreen || view.captureSource!==source){console.error('PARTIAL_GEOMETRY_DROPPED');Qt.exit(14);return}RenderingState.geometry={'1':{at:[0,0],size:[100,100],visible:false,opacity:0}};step++;return}
  if(step===7){if(view.onScreen || view.captureSource!==null){console.error('STALE_WORKSPACE_VISIBLE');Qt.exit(12);return}RenderingState.geometry={'1':{at:[0,0],size:[100,100],visible:true,opacity:1}};step++;return}
  if(step===8){if(!view.onScreen || view.captureSource!==source){Qt.exit(13);return}source.closed();step++;return}
  for(let n=0;n<10;n++){view.stopped();view.restart()}
  if(view.captureSource!==null || view.live || view.restartFailures!==0){console.error('CLOSED_CAPTURE_RESTARTED');Qt.exit(7);return}
  console.log('CLOSED_CAPTURE_DETACHED_OK');Qt.quit()
 }}
}'''
   for factor in ('1','2'):
    output=qml.Interface.run_qml(self,directory,fixture,factor)
    self.assertIn('CLOSED_CAPTURE_DETACHED_OK',output)
    self.assertNotIn('Binding loop',output)

if __name__=='__main__':unittest.main()
