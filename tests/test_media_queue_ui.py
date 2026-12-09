"""Actual compiled Playing Next with a private MPRIS player and real backend."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
from PIL import Image

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['source','environment','output']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert e['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-');e.pop('DISPLAY',None)
 with tempfile.TemporaryDirectory(prefix='qi-review-queue-ui-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item)
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SESSION_BUS_ADDRESS='unix:path='+tmp+'/bus',QT_QPA_PLATFORMTHEME='',QA_MEDIA_ART='')
  bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,env=e);e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip()
  app=service=None;qs=e['QUICKINTOSH_TEST_QS'];python='/nix/store/5rziv4y1hvkimk8d1x20k7afh9p5z1qd-python3-3.14.7-env/bin/python3'
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import "island-shelf" as Shelf
ShellRoot{
 TestCase{id:pointer;when:false;name:'QueuePointer'}
 SignalSpy{id:reorderSpy;target:queue;signalName:'requestReorder'}
 PanelWindow{id:win;anchors{top:true;left:true}implicitWidth:460;implicitHeight:430;color:'#101419'
  Shelf.QueueShelf{id:queue;anchors.fill:parent;anchors.margins:24;showPlayer:false}
 }
 function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const hit=find(child,name);if(hit)return hit}return null}
 IpcHandler{target:'queueQA'
  function state():string{const list=find(queue,'queue-tracks'),label=find(queue,'queue-status');return JSON.stringify({player:queue.player,watching:queue.watching,loading:queue.loading,data:queue.queue,count:list.count,next:queue.nextItems,status:label.text,statusVisible:label.visible,workerReady:ShelfState.ready,dragging:queue.dragging,reordering:ShelfState.queueReordering,held:ShelfState.interactionCount,order:Array.from({length:list.count},(_,i)=>list.model.get(i).entry.id),moves:reorderSpy.count,moveArgs:Array.from(reorderSpy.signalArguments,args=>Array.from(args))})}
  function sample(name:string):void{queue.reviewQueue=name==='live' ? null:name==='loading' ? {items:[]}:name==='empty' ? {items:[],fetched:true,supported:true}:name==='error' ? {items:[],fetched:true,status:'error'}:{items:[],fetched:true,status:'unsupported'}}
  function reopen():void{win.visible=false;Qt.callLater(()=>win.visible=true)}
  function jump():void{const list=find(queue,'queue-tracks'),row=list.itemAtIndex(0);pointer.mouseClick(row,80,row.height/2,Qt.LeftButton)}
  function reorderSample():void{queue.reviewQueue={items:['a','b','c'].map(id=>({id:id,title:id,artist:'Artist',art:'',length:120})),fetched:true,supported:true,reorderable:true,revision:'r1'}}
  function pressHandle():void{const row=find(queue,'queue-tracks').itemAtIndex(0),handle=find(row,'queue-drag-handle');pointer.mousePress(handle,16,20,Qt.LeftButton)}
  function moveHandle():void{const list=find(queue,'queue-tracks'),row=list.itemAtIndex(0),handle=find(row,'queue-drag-handle'),p=handle.mapToItem(list,16,20);pointer.mouseMove(list,p.x,170,20)}
  function releaseHandle():void{const list=find(queue,'queue-tracks');pointer.mouseRelease(list,list.width-39,170,Qt.LeftButton)}
  function staleQueue():void{queue.reviewQueue=Object.assign({},queue.reviewQueue,{revision:'r2',items:[queue.reviewQueue.items[0],queue.reviewQueue.items[2],queue.reviewQueue.items[1]]})}
  function capture(path:string):void{queue.grabToImage(result=>result.saveToFile(path))}
 }
}''')
  log=a.output/'qml.log';records=[]
  try:
   service=subprocess.Popen([python,str(Path(__file__).parent/'fixtures/mpris_player.py'),tmp+'/actions.jsonl'],env=e,stdout=subprocess.PIPE,stderr=(a.output/'service.log').open('w'),text=True);assert service.stdout.readline().strip()=='MPRIS_QA_READY'
   with log.open('w') as f:app=subprocess.Popen([qs,'-p',tmp],env=e,stdout=f,stderr=f)
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','queueQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+22;last={}
    while time.monotonic()<end:
     assert app.poll() is None,log.read_text()[-5000:]
     try:
      last=json.loads(ipc('state'))
      if predicate(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(last)
   def capture(name):
    path=a.output/(name+'.png');ipc('capture',str(path));end=time.monotonic()+5
    while time.monotonic()<end:
     try:Image.open(path).load();return
     except OSError:time.sleep(.05)
    raise AssertionError(name)
   state=wait(lambda s:s['count']==1 and s['next'][0]['title']=='Future Nostalgia');records.append(dict(case='live',state=state));capture('live')
   # AddTrack publishes later; the subscribed signal must update the real UI.
   media=root/'sample.wav';media.write_bytes(b'RIFF-owned-test')
   subprocess.run(['gdbus','call','--session','--dest',state['player'],'--object-path','/org/mpris/MediaPlayer2','--method','org.mpris.MediaPlayer2.TrackList.AddTrack',media.as_uri(),state['data']['items'][-1]['id'],'false'],env=e,check=True,stdout=subprocess.DEVNULL,timeout=5)
   records.append(dict(case='track-added',state=wait(lambda s:s['count']==2)))
   ipc('jump');records.append(dict(case='jump-current',state=wait(lambda s:s['count']==1 and s['next'][0]['title']=='Added media')))
   ipc('reopen');records.append(dict(case='reopened',state=wait(lambda s:s['watching'] and s['count']==1)))
   for case,needle in [('loading','Loading'),('empty','empty'),('error','Retrying'),('unsupported','does not expose')]:
    ipc('sample',case);state=wait(lambda s:s['count']==0 and s['statusVisible'] and needle in s['status']);records.append(dict(case=case,state=state));capture(case)
   ipc('sample','loading');wait(lambda s:s['loading']);records.append(dict(case='loading-deadline',state=wait(lambda s:not s['loading'] and 'Retrying' in s['status'])))
   ipc('reorderSample');wait(lambda s:s['count']==3)
   ipc('pressHandle');wait(lambda s:s['dragging'] and s['held']==1)
   ipc('moveHandle');records.append(dict(case='drag-preview',state=wait(lambda s:s['order']==['b','c','a'])))
   ipc('releaseHandle');state=wait(lambda s:s['moves']==1 and not s['reordering'] and not s['dragging'] and s['held']==0)
   assert state['moveArgs'][0]==['a','c','after','r1'],state
   assert state['order']==['a','b','c'],'Rejected native operation must restore confirmed order'
   records.append(dict(case='rejected-move-rollback',state=state))
   ipc('pressHandle');wait(lambda s:s['dragging']);ipc('moveHandle');wait(lambda s:s['order']==['b','c','a'])
   ipc('staleQueue');state=wait(lambda s:not s['dragging'] and s['held']==0 and s['order']==['a','c','b']);ipc('releaseHandle')
   assert state['moves']==1,'An invalidated drag must not submit another move';records.append(dict(case='changed-queue-cancels-drag',state=state))
   ipc('sample','live');wait(lambda s:s['count']==1)
   service.terminate();service.wait(timeout=5);state=wait(lambda s:not s['player'] and s['count']==0 and 'Play music' in s['status']);records.append(dict(case='player-gone',state=state));capture('player-gone')
   service=subprocess.Popen([python,str(Path(__file__).parent/'fixtures/mpris_player.py'),tmp+'/actions.jsonl'],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);assert service.stdout.readline().strip()=='MPRIS_QA_READY'
   records.append(dict(case='player-returned',state=wait(lambda s:s['count']==1 and s['next'][0]['title']=='Future Nostalgia')))
   assert '"method": "GoTo"' in (root/'actions.jsonl').read_text()
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration','Cannot assign']:assert term not in log.read_text(),log.read_text()[-6000:]
   (a.output/'result.json').write_text(json.dumps(records,indent=2));print('PASS real compiled queue/TrackAdded/GoTo/reopen/player disappearance+return; drag handle, native-move request, rollback and stale-drag cancellation; loading/empty/error/unsupported UI states')
  finally:
   for proc in [app,service,bus]:
    if proc and proc.poll() is None:proc.terminate();proc.wait(timeout=5)

if __name__=='__main__':main()
