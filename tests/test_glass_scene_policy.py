"""Regression checks against the compiled shared backdrop's actual expressions."""
from pathlib import Path
import os,shutil,subprocess,unittest
SOURCE=os.environ.get('QUICKINTOSH_TEST_SHELL_SOURCE','')
NODE=shutil.which('node')

def block(source,anchor):
 start=source.index('{',source.index(anchor));depth=0
 for end in range(start,len(source)):
  depth+=(source[end]=='{')-(source[end]=='}')
  if depth==0:return source[start+1:end]
 raise AssertionError('Unbalanced production block: '+anchor)

@unittest.skipUnless(SOURCE and NODE,'Compiled shell and Node required')
class ScenePolicy(unittest.TestCase):
 def setUp(self):
  self.windows=(Path(SOURCE)/'components/glass/GlassWindows.qml').read_text()
  self.tracker=(Path(SOURCE)/'components/glass/GlassTracker.qml').read_text()
 def js(self,body):
  result=subprocess.run([NODE,'--input-type=module','-e',"import assert from 'node:assert/strict';\n"+body],capture_output=True,text=True,timeout=10)
  self.assertEqual(result.returncode,0,result.stderr)
 def test_partial_geometry_uses_visible_workspace_without_leaking_other_workspaces(self):
  expression=self.windows.split('readonly property bool onScreen:',1)[1].split('readonly property bool shown:',1)[0].strip()
  self.js('''let visible=true;
const root={preciseGeometry:true,monitorObject:{},workspaceVisible:()=>visible,excludes:()=>false};
const modelData={wayland:{},workspace:{id:1}},viewport={rendered:null},GlassTracker={fast:false};
const ipc={hidden:false,mapped:true,at:[0,0],size:[100,100]};
function shown(){return ('''+expression+''')}
assert.equal(shown(),true,'a missing per-window entry is not an empty desktop');
visible=false;assert.equal(shown(),false,'hidden workspace must not leak');
visible=true;viewport.rendered={visible:false};assert.equal(shown(),false);
viewport.rendered={visible:true};assert.equal(shown(),true);
ipc.hidden=true;assert.equal(shown(),false);ipc.hidden=false;
modelData.wayland=null;assert.equal(shown(),false);modelData.wayland={};
visible=false;assert.equal(shown(),false);GlassTracker.fast=true;assert.equal(shown(),true);
''')
 def test_focus_history_does_not_replace_compositor_stacking_order(self):
  order=block(self.windows,'readonly property var stackOrder:')
  rank=block(self.windows,'readonly property real rank:')
  self.js('''const root={addressOf:x=>String(x||'').replace(/^0x/i,'').toLowerCase()};
const red={address:'0xAA',focusHistoryID:0},green={address:'0xbb',focusHistoryID:7};
const GlassTracker={clientsSnapshot:[red,green]};
function update(){root.stackOrder=(()=>{'''+order+'''})();}
function z(ipc){return -(()=>{'''+rank+'''})();}
update();assert.ok(z(green)>z(red),'focused red is still below green');
GlassTracker.clientsSnapshot.reverse();update();assert.ok(z(red)>z(green),'raising red must change the sampled stack');
''')
 def test_new_pending_window_invalidates_old_latch_even_after_timeout(self):
  check=block(self.windows,'function check()')
  self.js('''let waiting=true;
const root={capturing:true,latched:true,everLatched:true,monitorObject:{},visibleRegion:{width:200,height:100},requiredSnapshot:1,graceDone:true,pending:0,timedOut:true,expectedPending:()=>waiting};
const GlassTracker={captureBlocked:false,snapshotSerial:2};function check(){'''+check+'''}
check();assert.equal(root.latched,false,'timeout must not expose wallpaper instead of a real window');
waiting=false;check();assert.equal(root.latched,true);
root.pending=1;check();assert.equal(root.latched,false);
root.pending=0;check();assert.equal(root.latched,true);
GlassTracker.captureBlocked=true;check();assert.equal(root.latched,false,'a blocked capture has no window pixels');
''')
 def test_existing_translucent_texture_counts_as_ready(self):
  pending=block(self.windows,'function expectedPending()')
  self.js('''const client={address:'a',class:'test',at:[0,0],size:[100,100]};
const view={ipc:client,hasContent:true,opacity:.45};
const root={normalizedIpc:x=>x,excludes:()=>false,workspaceVisible:()=>true,opacityFor:()=>1,monitorX:0,monitorY:0,visibleRegion:{x:0,y:0,width:100,height:100},addressOf:x=>x};
const GlassTracker={clientsSnapshot:[client]},windowsRepeater={count:1,itemAt:()=>view};
const addressOf=root.addressOf;function pending(){'''+pending+'''}
assert.equal(pending(),false,'a fading window still has valid captured pixels');
view.hasContent=false;assert.equal(pending(),true);
''')
 def test_focus_refreshes_only_when_an_inventory_is_in_use(self):
  event=block(self.tracker,'function onRawEvent(event)')
  self.js('''let refreshes=0,geometry=0;
const root={workspaceInventoryEvents:[],refreshFocusInventory:()=>refreshes++,geometryEvents:[],transitionEvents:[],captureUsers:1,inventoryUsers:0,clientsUpdated:100,refreshWindows:()=>refreshes++,refreshMonitorSnapshot:()=>{},markActive:()=>{}};
const RenderingState={updateGeometry:()=>geometry++},windowSettle={restart:()=>{}};
function raw(event){'''+event+'''}
raw({name:'activewindowv2'});assert.equal(refreshes,1);assert.equal(geometry,1);assert.equal(root.clientsUpdated,0);
root.captureUsers=0;raw({name:'activewindow'});assert.equal(refreshes,1);assert.equal(geometry,1);
root.inventoryUsers=1;raw({name:'activewindow'});assert.equal(refreshes,2);assert.equal(geometry,1);
''')
if __name__=='__main__':unittest.main()
